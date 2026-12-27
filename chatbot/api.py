import os
from pathlib import Path
from threading import Lock
from typing import Literal
from uuid import uuid4

import pandas as pd
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from chatbot.chatbot import create_state, introduction, process_message
from chatbot.predict import predict

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "data_karhbti_model_ready.csv"


def load_catalog():
    df = pd.read_csv(DATA, sep=";", encoding="utf-8-sig")
    modeles = (
        df.groupby("marque")["modele"]
        .apply(lambda series: sorted(series.dropna().unique()))
        .to_dict()
    )
    return {
        "marques": sorted(df["marque"].dropna().unique()),
        "modeles": modeles,
        "carburants": sorted(df["carburant"].dropna().unique()),
        "boites": sorted(df["boite"].dropna().unique()),
        "villes": sorted(df["ville"].dropna().unique()),
        "bounds": {
            "annee_min": int(df["annee"].min()),
            "annee_max": int(df["annee"].max()),
            "km_max": int(df["kilometrage"].max()),
            "cv_min": int(df["puissance_fiscale"].min()),
            "cv_max": int(df["puissance_fiscale"].max()),
        },
    }


class StartChatRequest(BaseModel):
    language: Literal["fr", "en"] = "fr"


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


app = FastAPI(title="Karhbti Price Chatbot API", version="1.0.0")
allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:4200,http://127.0.0.1:4200",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

catalog = load_catalog()
sessions = {}
sessions_lock = Lock()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/catalog")
def get_catalog():
    return catalog


@app.post("/api/chat/sessions", status_code=201)
def start_chat(request: StartChatRequest):
    session_id = str(uuid4())
    state = create_state()
    with sessions_lock:
        sessions[session_id] = {
            "language": request.language,
            "state": state,
            "estimate": None,
            "lock": Lock(),
        }
    return {
        "session_id": session_id,
        "reply": introduction(request.language),
        "pending": state["pending"],
        "completed": state["completed"],
        "features": state["features"],
        "estimate": None,
    }


@app.post("/api/chat/sessions/{session_id}/messages")
def send_message(session_id: str, request: ChatMessageRequest):
    with sessions_lock:
        session = sessions.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Chat session not found")

    with session["lock"]:
        with sessions_lock:
            if sessions.get(session_id) is not session:
                raise HTTPException(status_code=404, detail="Chat session not found")
            reply, features = process_message(
                request.message,
                session["state"],
                catalog,
                session["language"],
            )
            if not session["state"]["completed"]:
                session["estimate"] = None
            state = {
                "pending": session["state"]["pending"],
                "completed": session["state"]["completed"],
                "features": dict(session["state"]["features"]),
            }

        estimate = predict(features) if features is not None else None
        if estimate is not None:
            session["estimate"] = estimate

        return {
            "session_id": session_id,
            "reply": reply,
            "pending": state["pending"],
            "completed": state["completed"],
            "features": state["features"],
            "estimate": estimate if estimate is not None else session["estimate"],
        }


@app.delete("/api/chat/sessions/{session_id}", status_code=204)
def delete_chat(session_id: str):
    with sessions_lock:
        session = sessions.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Chat session not found")
    with session["lock"]:
        with sessions_lock:
            if sessions.pop(session_id, None) is None:
                raise HTTPException(status_code=404, detail="Chat session not found")
    return Response(status_code=204)
