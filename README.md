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
├── chatbot/
└── interface/
```

## Extraction intelligente avec LLM

Le chatbot intègre un système hybride combinant
un Large Language Model (Google Gemini) et des
règles d'extraction classiques (Regex).

### Fonctionnalités

- Extraction automatique depuis un texte libre.
- Prise en charge du français et de l'anglais.
- Extraction des huit caractéristiques du véhicule.
- Conversion des valeurs numériques exprimées en texte.
- Validation des caractéristiques avec le catalogue.
- Vérification de la compatibilité marque-modèle.
- Détection des informations manquantes.
- Dialogue guidé pour compléter les informations.
- Fallback Regex en cas d'indisponibilité de Gemini.

### Configuration sous Windows PowerShell

Configurer les variables d'environnement :

```powershell
$env:GEMINI_API_KEY = Read-Host "API Key"
$env:GEMINI_MODEL = "gemini-3.1-flash-lite"
```

La clé API ne doit jamais être enregistrée
dans le code source ou publiée sur GitHub.

### Exemple d'utilisation

Message utilisateur :

"Je vends une Renault Clio de 2017 avec
110 mille km, essence, boite manuelle,
5 chevaux fiscaux a Sfax."

Données extraites :

```json
{
  "marque": "renault",
  "modele": "clio",
  "annee": 2017,
  "kilometrage": 110000,
  "carburant": "essence",
  "boite": "manuelle",
  "puissance_fiscale": 5,
  "ville": "sfax"
}
```

### Fichiers concernés

- chatbot/llm_extractor.py : extraction LLM,
  validation et extraction hybride.
- chatbot/chatbot.py : intégration dans le dialogue.
- tests/test_llm_extractor.py : tests automatisés.

### Tests automatisés

```bash
python -m unittest discover -s tests -p "test_llm_extractor.py" -v
```

Les 12 tests automatisés couvrent la validation,
les valeurs incorrectes, les champs manquants,
les erreurs API, le fallback Regex et la conversation.

### Lancement de l'API

```bash
python -m uvicorn chatbot.api:app --reload
```

Documentation interactive :

http://127.0.0.1:8000/docs

### Limites

Le LLM est utilisé uniquement pour extraire
les caractéristiques du véhicule.

L'estimation du prix reste assurée par le modèle
de Machine Learning du projet.

L'extraction LLM dépend de la disponibilité
de l'API Gemini. En cas d'erreur, le chatbot
utilise les règles Regex existantes.

Les descriptions ambiguës peuvent nécessiter
des questions complémentaires.

## Équipe

Projet tutoré – Mastère professionnel Ingénierie des systèmes d'information et Data Science.

Université de Tunis El Manar – FSEGT  
Année universitaire 2026–2027

**Membres :** Fatma Derouiche, Ghofrane Maddouri, Wael Ghouma, Ela Rebai, Ons Ouni et Nourine Souid.

**Encadrant :** Nidhal Jelassi

## Frontend Angular

The Angular frontend was generated with Angular CLI 21.2.7.

From the repository root, start the development server:

```bash
cd interface
npm start
```

Open `http://localhost:4200/`. To build the frontend or run its unit tests:

```bash
npm run build
npm test
```

For Angular CLI documentation, see the [Angular CLI overview and command reference](https://angular.dev/tools/cli).

