# 🚗 Karhbti Price
 
**Plateforme intelligente d'estimation des prix des voitures d'occasion en Tunisie**
 
Karhbti Price estime le prix d'une voiture d'occasion à partir d'annonces réelles du marché tunisien. Un chatbot bilingue (français / anglais) guide l'utilisateur, ou comprend une simple phrase comme *« Renault Clio 2017, 110 mille km, essence, manuelle, 5 CV à Sfax »*, puis affiche le **prix estimé**, une **fourchette de prix** et les **facteurs qui influencent le prix**.
 
> Projet tutoré – Mastère professionnel Ingénierie des systèmes d'information et Data Science, Université de Tunis El Manar – FSEGT (2026–2027).
 
## Sommaire
 
- [Fonctionnalités](#fonctionnalités)
- [Architecture](#architecture)
- [Technologies](#technologies)
- [Données](#données)
- [Modèles de Machine Learning](#modèles-de-machine-learning)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Chatbot et extraction par LLM](#chatbot-et-extraction-par-llm)
- [Tests](#tests)
- [Organisation du projet](#organisation-du-projet)
- [Équipe](#équipe)
 
## Fonctionnalités
 
- **Collecte** des annonces par Web Scraping (trois sites tunisiens).
- **Préparation** des données : fusion, nettoyage, analyse exploratoire.
- **Modèles** de prédiction comparés : régression linéaire, Random Forest, XGBoost.
- **Estimation** du prix d'un véhicule avec une fourchette de prix.
- **Explication** des prédictions avec SHAP.
- **Chatbot bilingue** (français / anglais) avec dialogue guidé et validation des réponses.
- **Extraction intelligente** des caractéristiques depuis un texte libre (LLM Gemini + règles Regex).
- **Analyse du marché** : comparaison avec les prix des annonces similaires.
- **Interface web** Angular reliée au chatbot par une API FastAPI.
 
## Architecture
 
```mermaid
flowchart LR
    A["Annonces<br/>Automobile.tn, Tayara.tn, Baniola.tn"] --> B["Web Scraping"]
    B --> C["Nettoyage et préparation"]
    C --> D["Entraînement ML<br/>Linéaire, Random Forest, XGBoost"]
    D --> E[("Modèle sauvegardé")]
 
    U(["Utilisateur"]) <--> F["Interface Angular"]
    F <--> G["API FastAPI"]
    G --> H["Chatbot : dialogue guidé"]
    H --> I["Extraction LLM Gemini<br/>repli Regex"]
    H --> E
```
 
Le modèle de langage sert **uniquement à comprendre le texte** de l'utilisateur. Le prix est toujours calculé par le modèle de Machine Learning du projet.
 
## Technologies
 
| Domaine | Outils |
| :--- | :--- |
| Langage principal | **Python** |
| Traitement des données | **Pandas**, **NumPy** |
| Web Scraping | **BeautifulSoup**, **Requests** |
| Machine Learning | **Scikit-learn**, **XGBoost** |
| Visualisation | **Matplotlib**, **Seaborn** |
| Explicabilité | **SHAP** |
| API du chatbot | **FastAPI** |
| Interface finale | **Angular** |
| Extraction intelligente | **Google Gemini** (LLM) et **Regex** |
 
## Données
 
Les annonces proviennent de trois plateformes :
 
- [Automobile.tn](https://www.automobile.tn)
- [Tayara.tn](https://www.tayara.tn)
- [Baniola.tn](https://www.baniola.tn)
 
Le dataset préparé contient **4 594 annonces** et **8 variables explicatives** :
 
| Variable | Description |
| :--- | :--- |
| `marque` | Marque du véhicule |
| `modele` | Modèle |
| `annee` | Année de mise en circulation |
| `kilometrage` | Kilométrage (km) |
| `carburant` | Essence, diesel… |
| `boite` | Boîte de vitesses |
| `puissance_fiscale` | Puissance fiscale (CV) |
| `ville` | Ville de l'annonce |
 
La **variable cible** est le prix en dinars tunisiens (DT).
 
 
## Modèles de Machine Learning
 
Trois modèles sont entraînés et comparés :
 
1. **Régression linéaire** : modèle de référence (baseline).
2. **Random Forest**.
3. **XGBoost**.
 
Les performances sont mesurées avec quatre métriques : **MAE**, **RMSE**, **R²** et **MAPE**. Les résultats détaillés sont enregistrés dans `results/`.
 
## Installation
 
### Prérequis
 
- Python 3.10 ou supérieur
- Node.js 20.19 ou supérieur (pour l'interface Angular, voir la [documentation Angular](https://angular.dev))
- Git
- Une clé API Google Gemini (facultative, pour l'extraction par LLM)
 
### Installation du projet
 
```bash
git clone <URL_DU_DEPOT>
cd Karhbti-Price
 
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
 
pip install -r requirements.txt
```
 
Pour l'interface Angular :
 
```bash
cd interface
npm install
```
 
## Utilisation
 
### 1. Entraîner les modèles
 
```bash
python src/train_linear.py
python src/train_xgb.py
```
 
Les résultats sont enregistrés dans `results/` et les modèles entraînés dans `models/`.
 
### 2. Configurer Gemini (facultatif)
 
La clé API ne doit **jamais** être écrite dans le code ni publiée sur GitHub : elle se configure uniquement par variables d'environnement.
 
**Windows PowerShell**
 
```powershell
$env:GEMINI_API_KEY = Read-Host "API Key"
$env:GEMINI_MODEL = "gemini-3.1-flash-lite"
```
 
**Linux / macOS**
 
```bash
export GEMINI_API_KEY="votre_cle"
export GEMINI_MODEL="gemini-3.1-flash-lite"
```
 
### 3. Lancer l'API du chatbot
 
```bash
python -m uvicorn chatbot.api:app --reload
```
 
Documentation interactive de l'API : <http://127.0.0.1:8000/docs>
 
### 4. Lancer l'interface Angular
 
Dans un second terminal :
 
```bash
cd interface
npm start
```
 
Ouvrir <http://localhost:4200/>. Pour construire le frontend ou lancer ses tests unitaires :
 
```bash
npm run build
npm test
```
 
## Chatbot et extraction par LLM
 
Le chatbot combine deux façons de recueillir les informations :
 
- **Dialogue guidé** : une question à la fois, une validation de chaque réponse et un message d'aide si la réponse est invalide.
- **Extraction depuis un texte libre** : l'utilisateur décrit sa voiture en une phrase, et le chatbot ne pose que les questions manquantes.
 
L'extraction est **hybride** : le LLM (Google Gemini) est complété par des règles d'extraction classiques (Regex).
 
### Capacités de l'extraction
 
- Prise en charge du français et de l'anglais.
- Extraction des huit caractéristiques du véhicule.
- Validation des valeurs avec le catalogue de marques et de modèles.
- Vérification de la compatibilité marque-modèle.
- Détection des informations manquantes, puis dialogue guidé pour les compléter.
- **Repli automatique sur les règles Regex** si l'API Gemini est indisponible.
 
### Exemple
 
Message de l'utilisateur :
 
> Je vends une Renault Clio de 2017 avec 110 mille km, essence, boite manuelle, 5 chevaux fiscaux a Sfax.
 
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
 
| Fichier | Rôle |
| :--- | :--- |
| `chatbot/llm_extractor.py` | Extraction LLM, validation et extraction hybride |
| `chatbot/chatbot.py` | Intégration dans le dialogue |
| `chatbot/api.py` | API FastAPI du chatbot |
| `tests/test_llm_extractor.py` | Tests automatisés de l'extraction |
 
### Limites
 
- Le LLM extrait uniquement les caractéristiques : **l'estimation du prix reste assurée par le modèle de Machine Learning**.
- L'extraction dépend de la disponibilité de l'API Gemini ; en cas d'erreur, le chatbot utilise les règles Regex.
- Les descriptions ambiguës peuvent nécessiter des questions complémentaires.
- Le texte saisi est transmis au fournisseur du LLM : ne saisissez aucune donnée personnelle.
- L'estimation est **indicative** : l'état réel du véhicule n'est pas pris en compte.
 

 
## Organisation du projet
 
```text
Karhbti-Price/
├── data/            # Jeux de données (bruts et préparés)
├── notebook/        # Analyse exploratoire et expérimentations
├── src/             # Scripts d'entraînement des modèles
├── models/          # Modèles entraînés
├── results/         # Métriques et graphiques
├── Web Scraping/    # Scripts de collecte des annonces
├── chatbot/         # Dialogue, extraction LLM et API FastAPI
├── interface/       # Interface Angular
├── api/           # APi avec FastApi
└── requirements.txt # Dépendances Python
```
 
## Équipe
 
Projet tutoré – Mastère professionnel Ingénierie des systèmes d'information et Data Science.
Université de Tunis El Manar – FSEGT · Année universitaire 2026–2027.
 
**Membres :** Fatma Derouiche, Ghofrane Maddouri, Wael Ghouma, Ela Rebai, Ons Ouni et Nourine Souid.
 
**Encadrant :** Nidhal Jelassi
 