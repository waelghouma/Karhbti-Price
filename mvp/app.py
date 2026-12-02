from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Karhbti Price - MVP")


@st.cache_resource
def charger():
    return joblib.load(Path(__file__).resolve().parent / "model_mvp.joblib")


art = charger()
b = art["bornes"]

st.title("Karhbti Price (MVP)")
st.caption("Version avec régression linéaire.")

# Ordre du scénario du cahier des charges / liste figée US44
marque = st.selectbox("Marque", sorted(art["marques"]))
modele = st.selectbox("Modèle", art["marques"][marque])
annee = st.number_input("Année", b["annee"][0], b["annee"][1], 2017)
carburant = st.selectbox("Carburant", art["carburants"])
boite = st.selectbox("Boîte", art["boites"])
km = st.number_input("Kilométrage (km)", 0, b["km_max"], 110_000, step=1000)
ville = st.selectbox("Ville", art["villes"])
cv = st.number_input("Puissance fiscale (CV)", b["cv"][0], b["cv"][1],
                     int(art["cv_median"]))

if st.button("Estimer le prix"):
    X = pd.DataFrame([{
        "marque": marque, "modele": modele, "carburant": carburant,
        "boite": boite, "ville": ville,
        "age": art["annee_reference"] - annee,
        "kilometrage": km, "puissance_fiscale": cv,
    }])
    prix = float(np.exp(art["model"].predict(X))[0])
    st.success(f"Prix estimé : {round(prix, -2):,.0f} TND".replace(",", " "))
