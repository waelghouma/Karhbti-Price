# Karhbti Price — Sprint 2 : audit des données et modélisation

## 1. Objectif

Préparer un jeu de données exploitable pour prédire le prix des voitures d'occasion en Tunisie, puis comparer trois modèles : régression linéaire (baseline), Random Forest et XGBoost.

Ce document décrit les contrôles réalisés sur le dataset et le protocole prévu pour le Sprint 2.

## 2. Source et état initial

Le fichier retenu comme source est `data/data.csv`, sur la branche `develop` du dépôt. Il contient 4 714 lignes et 16 colonnes. Il a été choisi parce que son historique Git est plus récent que celui de `data/cars_cleaned.csv` sur `main`. Cela ne signifie pas, à lui seul, qu'il est plus propre.

Les colonnes initiales sont :

`marque_modele`, `prix`, `kilometrage`, `annee`, `boite`, `puissance_fiscale`, `carburant`, `ville`, `url`, `date_collecte`, `marque`, `modele`, `source`, `type_vendeur`, `type_prix`, `date_annonce_brute`.

## 3. Problèmes relevés pendant l'audit

- Variantes de formatage dans les textes : majuscules/minuscules, accents et espaces.
- Quelques noms de modèles semblaient incomplets ou tronqués (ex. `rav`, `santa`, `grande`, `i`). Ils ne doivent pas être complétés par supposition.
- Valeurs numériques à contrôler : kilométrage nul, kilométrage très élevé ou égal à 500 000 km, puissance fiscale élevée.
- Valeurs manquantes dans certaines colonnes, notamment URL et date de collecte pour une partie des annonces.
- Des lignes partageaient certaines caractéristiques. Une signature partielle identique ne prouve pas que deux annonces sont le même véhicule.
- Certaines catégories de carburant doivent rester distinctes (`hybride`, `hybride essence`, `hybride diesel`) tant qu'une règle métier validée ne justifie pas leur fusion.

Le script historique `src/preparer_donnees.py` a également été examiné. Il réduit souvent le nom du modèle au premier mot et fusionne `hybride essence` avec `hybride`. Ces transformations peuvent faire perdre de l'information. Le pipeline Sprint 2 doit utiliser le nouveau fichier nettoyé, et non recréer silencieusement ces transformations historiques.

## 4. Nettoyage réalisé

Le notebook de nettoyage a appliqué des règles explicites et conservatrices :

- Normalisation des textes et des espaces.
- Harmonisation de variantes vérifiées de noms de modèles.
- Conversion des colonnes numériques.
- Exclusion des lignes sans prix exploitable, sans année valide ou sans marque/modèle utilisable.
- Mise à part des modèles potentiellement tronqués pour vérification humaine.
- Mise à part des valeurs suspectes (kilométrage nul, kilométrage inhabituel, valeur plafond de 500 000 km, puissance fiscale supérieure à 30 CV).
- Audit des doublons exacts et des signatures similaires, sans supprimer automatiquement les annonces simplement similaires.
- Conservation des valeurs rares ou atypiques lorsqu'elles restent plausibles et ne sont pas invalides.
- Conservation des informations manquantes dans les variables explicatives lorsqu'elles sont autorisées par les règles de nettoyage ; le fichier final exporté a ensuite été contrôlé.

Le nettoyage est volontairement prudent : une valeur inhabituelle n'est pas automatiquement une erreur.

## 5. Résultat du nettoyage

| Indicateur | Résultat |
|---|---:|
| Lignes initiales | 4 714 |
| Lignes dans le fichier prêt pour les modèles | 4 594 |
| Lignes mises à vérifier | 120 |
| Colonnes du fichier final | 9 |
| Valeurs manquantes dans le fichier final | 0 |
| Doublons exacts sur les 9 colonnes finales | 0 |
| Kilométrages nuls dans le fichier final | 0 |

Les 120 lignes à vérifier comportent les alertes suivantes (les catégories peuvent se chevaucher) :

| Motif | Occurrences |
|---|---:|
| Kilométrage annuel inhabituel | 69 |
| Kilométrage égal à 500 000 km | 27 |
| Puissance fiscale supérieure à 30 CV | 12 |
| Kilométrage égal à zéro | 11 |
| Kilométrage annuel très élevé | 3 |

Le fichier `rows_a_revoir.csv` contient les lignes concernées et leurs motifs. Les valeurs ont été isolées, pas déclarées fausses. Certaines peuvent être légitimes et nécessitent une vérification à partir de l'annonce d'origine.

## 6. Dataset utilisé pour la modélisation

Le fichier attendu par les scripts fournis est :

`data/data_karhbti_model_ready.csv`

Il doit être placé dans le dossier `data/` du projet. Le séparateur attendu est la virgule (CSV standard).

Les variables explicatives (X) sont :

- `marque`
- `modele`
- `annee`
- `kilometrage`
- `carburant`
- `boite`
- `puissance_fiscale`
- `ville`

La variable cible (y) est `prix`.

La variable `age` n'est pas incluse : elle est dérivée de `annee` et de l'année de référence, donc elle apporte une information redondante. Les URL, dates, source et identifiants techniques ne sont pas utilisés comme variables prédictives.

## 7. Protocole expérimental Sprint 2

Pour comparer les modèles de manière équitable :

- même dataset et mêmes colonnes ;
- séparation train/test de 80/20 avec `random_state=42` ;
- validation croisée KFold à 5 plis, mélangée, `random_state=42` pour le réglage de Random Forest et XGBoost ;
- prétraitement appris à l'intérieur du pipeline, donc ajusté uniquement sur les plis d'entraînement ;
- transformation logarithmique de la cible (`log1p`) appliquée de la même manière aux trois modèles ;
- métriques calculées sur les prix réels après retour à l'échelle DT : MAE, RMSE, R² et MAPE.

La régression linéaire sert de baseline. Random Forest et XGBoost sont réglés par validation croisée. Le jeu de test final ne doit pas être utilisé pour choisir les hyperparamètres.

## 8. État des User Stories

| US | Travail | État |
|---|---|---|
| US13 | Régression linéaire : MAE, RMSE, R², MAPE | À exécuter |
| US14 | Random Forest : réglage et métriques | Code existant à adapter et vérifier |
| US15 | XGBoost : réglage et métriques | À développer / exécuter |
| US16 | Comparaison des trois modèles | Après entraînement |
| US17 | SHAP : importance globale et explication locale | Après sélection du modèle |
| US18 | Fourchette de prix | À implémenter et valider |
| US19 | Sauvegarde et fonction `predict()` | À finaliser |
| MVP | Test de bout en bout avec une voiture en entrée | À réaliser avant la fin du sprint |

## 9. Limites à documenter

- Les 120 lignes mises à part n'ont pas toutes été vérifiées individuellement à partir des annonces originales.
- L'absence de valeurs manquantes et de doublons exacts dans le CSV final prouve une qualité structurelle, pas l'exactitude factuelle de chaque annonce.
- La fourchette de prix ne doit pas être présentée comme une garantie. Une MAPE globale utilisée comme marge symétrique est une approximation ; des quantiles d'erreurs sur un jeu de calibration peuvent fournir une fourchette mieux justifiée.
- Les résultats de modèles calculés avant le nettoyage ne sont pas directement comparables aux résultats Sprint 2. Les trois modèles doivent être réentraînés sur le même dataset et le même split.

## 10. Fichiers générés par le nettoyage

- `data_karhbti_model_ready.csv` : export utilisé pour les modèles.
- `rows_a_revoir.csv` : lignes à vérifier.
- `corrections_log.csv` : journal des corrections.
- `duplicate_groups.csv` : groupes de doublons potentiels.
- `column_profile.csv` : profil des colonnes.
- `formatting_variants.csv` : variantes de formatage.
- `quality_report.json` : rapport qualité.

