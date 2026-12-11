
from pathlib import Path
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "data_karhbti_model_ready.csv"

sys.path.insert(0, str(ROOT))
from mvp.predict import predict


st.set_page_config(page_title="Karhbti Price - MVP")

st.title("Karhbti Price")
st.caption("Estimation du prix des voitures en Tunisie")


@st.cache_data
def charger_donnees():
    return pd.read_csv(DATA, sep=";", encoding="utf-8-sig")


df = charger_donnees()

marques = sorted(df["marque"].dropna().unique())

carburants = sorted(df["carburant"].dropna().unique())
boites = sorted(df["boite"].dropna().unique())
villes = sorted(df["ville"].dropna().unique())

modeles = (
    df.groupby("marque")["modele"]
    .apply(lambda s: sorted(s.dropna().unique()))
    .to_dict()
)

annee_min = int(df["annee"].min())
annee_max = int(df["annee"].max())
km_max = int(df["kilometrage"].max())
cv_min = int(df["puissance_fiscale"].min())
cv_max = int(df["puissance_fiscale"].max())

cv_median = int(df["puissance_fiscale"].median())

st.subheader("Caractéristiques du véhicule")

marque = st.selectbox("Marque", marques)

modele = st.selectbox("Modèle", modeles.get(marque, []))

annee = st.number_input(
    "Année",
    min_value=annee_min,
    max_value=annee_max,
    value=min(2017, annee_max)
)

carburant = st.selectbox("Carburant", carburants)
boite = st.selectbox("Boîte de vitesses", boites)

km = st.number_input(
    "Kilométrage (km)",
    min_value=0,
    max_value=km_max,
    value=min(110000, km_max),
    step=1000
)

ville = st.selectbox("Ville", villes)

cv = st.number_input(
    "Puissance fiscale (CV)",
    min_value=cv_min,
    max_value=cv_max,
    value=max(cv_min, min(cv_median, cv_max))
)

if st.button("Estimer le prix", type="primary"):

    features = {
        "marque": marque,
        "modele": modele,
        "annee": int(annee),
        "kilometrage": int(km),
        "carburant": carburant,
        "boite": boite,
        "puissance_fiscale": int(cv),
        "ville": ville,
    }

    try:
        resultat = predict(features)

        st.divider()
        st.subheader("Résultat de l'estimation")

        st.metric(
            "Prix estimé",
            f"{resultat['prix']:,.0f} DT".replace(",", " ")
        )

        st.write(
            f"Intervalle de prédiction "
            f"({resultat['niveau_confiance'] * 100:.0f} % nominal) :"
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Prix minimum",
            f"{resultat['borne_basse']:,.0f} DT".replace(",", " ")
        )

        col2.metric(
            "Prix maximum",
            f"{resultat['borne_haute']:,.0f} DT".replace(",", " ")
        )

        st.divider()
        st.subheader("Facteurs influençant l'estimation")

        for facteur in resultat["facteurs"]:
            st.write(
                f"**{facteur['variable']}** : "
                f"{facteur['valeur']} — "
                f"{facteur['impact']:+,.0f} DT "
                f"({facteur['effet']})"
            )

    except Exception as e:
        st.error(f"Erreur lors de l'estimation : {e}")
