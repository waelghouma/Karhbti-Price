# Karhbti Price 

**Plateforme intelligente d'estimation des prix des voitures d'occasion en Tunisie**

## Présentation

Karhbti Price est un projet de Data Science et de Machine Learning visant à estimer le prix des voitures d'occasion sur le marché tunisien.

La plateforme utilise des annonces automobiles réelles pour entraîner des modèles de prédiction et proposera un chatbot bilingue (français / anglais) permettant aux utilisateurs d'obtenir une estimation, une fourchette de prix et des explications sur les facteurs qui influencent le prix.

## Fonctionnalités principales

- Collecte d'annonces automobiles par Web Scraping.
- Fusion, nettoyage et analyse des données.
- Entraînement et comparaison de modèles de Machine Learning.
- Estimation du prix d'un véhicule.
- Explication des prédictions avec SHAP.
- Chatbot bilingue pour accompagner les utilisateurs.
- Analyse et comparaison des prix du marché.

## Technologies utilisées

- **Python** : langage principal.
- **Pandas & NumPy** : traitement des données.
- **BeautifulSoup & Requests** : Web Scraping.
- **Scikit-learn & XGBoost** : Machine Learning.
- **Matplotlib & Seaborn** : visualisation.
- **SHAP** : explicabilité.
- **Streamlit** : MVP.
- **FastAPI & Angular** : technologies prévues pour la version finale.

## Dataset

Les données proviennent de trois plateformes :

- Automobile.tn
- Tayara.tn
- Baniola.tn

Le dataset préparé pour le Sprint 2 contient **4 594 annonces** et 8 variables explicatives : marque, modèle, année, kilométrage, carburant, boîte de vitesses, puissance fiscale et ville.

La variable cible est le prix en dinars tunisiens (DT).

## Modèles de Machine Learning

Trois modèles sont étudiés :

1. Régression linéaire (Baseline).
2. Random Forest.
3. XGBoost.

Les performances sont évaluées avec MAE, RMSE, R² et MAPE.

## Installation

```bash
git clone <URL_DU_DEPOT>
cd Karhbti-Price

python3 -m venv .venv
source .venv/bin/activate

pip install pandas numpy scikit-learn xgboost joblib
```

## Entraînement des modèles

```bash
python src/train_linear.py
python src/train_xgb.py
```

Les résultats sont enregistrés dans `results/` et les modèles entraînés dans `models/`.

## Organisation du projet

```text
Karhbti-Price/
├── data/
├── notebook/
├── src/
├── models/
├── results/
├── Web Scraping/
└── mvp/
```

## Équipe

Projet tutoré – Mastère professionnel Ingénierie des systèmes d'information et Data Science.

Université de Tunis El Manar – FSEGT  
Année universitaire 2026–2027

**Membres :** Fatma Derouiche, Ghofrane Maddouri, Wael Ghouma, Ela Rebai, Ons Ouni et Nourine Souid.

**Encadrant :** Nidhal Jelassi
