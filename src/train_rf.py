import hashlib, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, RandomizedSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

# ===== BLOC COMMUN (identique chez A et B) =====
RACINE = Path(__file__).resolve().parents[1]
CAT = ["marque", "modele", "carburant", "boite", "ville"]
NUM = ["annee", "kilometrage", "puissance_fiscale"]
CV = KFold(n_splits=5, shuffle=True, random_state=42)
SCORING = "neg_mean_absolute_error"

def charger():
    df = pd.read_csv(RACINE / "data" / "data_karhbti_pret.csv", sep=";")
    X, y = df[CAT + NUM], df["prix"]
    return train_test_split(X, y, test_size=0.2, random_state=42)

def empreinte(X_train, X_test, y_train, y_test):
    h = hashlib.sha256()
    for objet in (X_train, X_test, y_train, y_test):
        h.update(pd.util.hash_pandas_object(objet).values.tobytes())
    return h.hexdigest()[:12]

def construire(estimateur):
    prep = ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT)],
        remainder="passthrough")
    pipe = Pipeline([("prep", prep), ("model", estimateur)])
    return TransformedTargetRegressor(regressor=pipe, func=np.log1p, inverse_func=np.expm1)

def metriques(y, pred):
    return {"mae": round(float(mean_absolute_error(y, pred)), 2),
            "rmse": round(float(np.sqrt(mean_squared_error(y, pred))), 2),
            "r2": round(float(r2_score(y, pred)), 4),
            "mape": round(float(np.mean(np.abs((y - pred) / y)) * 100), 2)}

def sauvegarder(nom, fichier, modele, cv_mae, split, params):
    X_train, X_test, y_train, y_test = split
    res = metriques(y_test, modele.predict(X_test))
    res.update(cv_mae=round(float(cv_mae), 2), empreinte=empreinte(*split), params=params)
    (RACINE / "models").mkdir(exist_ok=True)
    (RACINE / "results").mkdir(exist_ok=True)
    joblib.dump(modele, RACINE / "models" / fichier, compress=3)
    chemin = RACINE / "results" / f"metrics_{nom}.json"
    chemin.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(nom, res)
# ===== FIN DU BLOC COMMUN =====

def main():
    split = charger()
    X_train, _, y_train, _ = split
    grille = {
        "regressor__model__n_estimators": [200, 400, 600],
        "regressor__model__max_depth": [30, None],
        "regressor__model__min_samples_leaf": [1, 2],
        "regressor__model__min_samples_split": [2, 4, 8],
        "regressor__model__max_features": [0.2, 0.3, 0.4, 0.5],
    }
    scores = {
        "mae": SCORING,
        "rmse": "neg_root_mean_squared_error",
        "r2": "r2",
        "mape": "neg_mean_absolute_percentage_error",
    }
    recherche = RandomizedSearchCV(
        construire(RandomForestRegressor(random_state=42)), grille,
        n_iter=40, cv=CV, scoring=scores, refit="mae",
        random_state=42, n_jobs=-1)
    recherche.fit(X_train, y_train)

    # Tableau comparatif des 40 combinaisons
    tableau = pd.DataFrame(recherche.cv_results_).sort_values("rank_test_mae")
    colonnes = ["params"] + [f"mean_test_{m}" for m in scores]
    (RACINE / "results").mkdir(exist_ok=True)
    tableau[colonnes].to_csv(RACINE / "results" / "comparaison_rf.csv", index=False)

    sauvegarder("random_forest", "model_rf.joblib", recherche.best_estimator_,
                -recherche.best_score_, split, recherche.best_params_)

if __name__ == "__main__":
    main()
