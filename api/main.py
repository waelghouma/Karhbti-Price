"""API REST de Karhbti Price : estimation, verdict et marché par modèle.

Lancer depuis la racine du projet :
    uvicorn api.main:app --reload
Documentation interactive : http://127.0.0.1:8000/docs
"""
from functools import lru_cache
from pathlib import Path
import sys

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from chatbot.predict import predict  # noqa: E402

DATA = ROOT / "data" / "data_karhbti_model_ready.csv"

app = FastAPI(title="Karhbti Price API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200", "http://127.0.0.1:4200"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class Voiture(BaseModel):
    """Caractéristiques d'une voiture envoyées par le chatbot."""
    marque: str
    modele: str
    annee: int = Field(ge=1980, le=2027)
    kilometrage: int = Field(ge=0)
    carburant: str
    boite: str
    puissance_fiscale: int = Field(ge=1, le=60)
    ville: str


class DemandeVerdict(Voiture):
    """Voiture + prix demandé dans l'annonce, en DT."""
    prix_annonce: float = Field(gt=0)


@lru_cache
def charger_donnees():
    """Charge une seule fois le dataset utilisé pour le marché par modèle."""
    return pd.read_csv(DATA, sep=";", encoding="utf-8-sig")


@app.get("/health")
def health():
    """Vérifie que l'API répond."""
    return {"status": "ok"}


@app.post("/predict")
def route_predict(voiture: Voiture):
    """Prix estimé, fourchette et 3 facteurs principaux."""
    try:
        return predict(voiture.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/verdict")
def route_verdict(demande: DemandeVerdict):
    """Estimation + verdict avantageux / correct / eleve pour un prix d'annonce."""
    donnees = demande.model_dump()
    prix_annonce = donnees.pop("prix_annonce")
    try:
        resultat = predict(donnees)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    prix_estime = resultat["prix"]
    if prix_annonce < resultat["borne_basse"]:
        evaluation = "avantageux"
    elif prix_annonce > resultat["borne_haute"]:
        evaluation = "eleve"
    else:
        evaluation = "correct"
    ecart_pct = (prix_annonce / prix_estime - 1) * 100
    return {
        **resultat,
        "prix_annonce": prix_annonce,
        "verdict": evaluation,
        "ecart_pct": round(ecart_pct, 2),
    }


@app.get("/marche/{marque}/{modele}")
def route_marche(marque: str, modele: str):
    """Statistiques de prix des annonces du dataset pour une marque et un modèle."""
    df = charger_donnees()
    prix = df[(df["marque"] == marque) & (df["modele"] == modele)]["prix"]
    if prix.empty:
        raise HTTPException(status_code=404, detail="Aucune annonce pour ce modèle.")
    return {
        "marque": marque,
        "modele": modele,
        "nb_annonces": int(len(prix)),
        "prix_min": float(prix.min()),
        "prix_median": float(prix.median()),
        "prix_moyen": round(float(prix.mean()), 2),
        "prix_max": float(prix.max()),
    }
