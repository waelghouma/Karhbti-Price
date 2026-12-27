
import unicodedata
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import (mean_absolute_error, mean_absolute_percentage_error,
                             mean_squared_error, r2_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

RACINE = Path(__file__).resolve().parent.parent
DATA = RACINE / "data" / "cars_cleaned.csv"     
SORTIE = RACINE / "chatbot" / "model_mvp.joblib"

ANNEE_REFERENCE = 2026                          
CATEGORIELLES = ["marque", "modele", "carburant", "boite", "ville"]
NUMERIQUES = ["age", "kilometrage", "puissance_fiscale"]


def _cle(texte: object) -> str:
    t = unicodedata.normalize("NFKD", str(texte).strip().lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def unifier_villes(serie: pd.Series) -> pd.Series:
    alias = {"kef": "le kef", "manouba": "la manouba"}
    cles = serie.map(lambda v: alias.get(_cle(v), _cle(v)))
    canon = serie.groupby(cles).agg(
        lambda s: max(s.value_counts().items(), key=lambda kv: (sum(c.isupper() for c in kv[0]), kv[1]))[0])
    return cles.map(canon)


df = pd.read_csv(DATA, encoding="utf-8-sig")
prix_fictifs = (df["source"] == "tayara.tn") & df["prix"].isin([1111, 1234, 12345])
df = df.loc[~prix_fictifs].copy()
df["ville"] = unifier_villes(df["ville"])
df["age"] = ANNEE_REFERENCE - df["annee"]

X, y = df[CATEGORIELLES + NUMERIQUES], df["prix"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)

prep = ColumnTransformer([
    ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORIELLES),
    ("num", SimpleImputer(strategy="median"), NUMERIQUES),
])
model = Pipeline([
    ("prep", prep),
    ("reg", ExtraTreesRegressor(
        n_estimators=200, min_samples_leaf=2, max_features=0.8,
        n_jobs=-1, random_state=42,
    )),
])
model.fit(X_tr, np.log(y_tr))

pred = np.exp(model.predict(X_te))
mae = mean_absolute_error(y_te, pred)
print(f"MAE  : {mae:,.0f} DT   (baseline notebook : 19 098 DT)")
print(f"RMSE : {np.sqrt(mean_squared_error(y_te, pred)):,.0f} DT")
print(f"R²   : {r2_score(y_te, pred):.3f}")
print(f"MAPE : {mean_absolute_percentage_error(y_te, pred):.1%}")

modeles = (df[df["modele"] != "Autres"].groupby("marque")["modele"]
           .unique().apply(sorted).to_dict())
joblib.dump({
    "model": model,
    "annee_reference": ANNEE_REFERENCE,
    "marques": modeles,
    "carburants": sorted(df["carburant"].unique()),
    "boites": sorted(b for b in df["boite"].unique() if b != "Non renseigné"),
    "villes": sorted(v for v in df["ville"].unique() if v != "Non renseigné"),
    "cv_median": float(X_tr["puissance_fiscale"].median()),
    "bornes": {"annee": (int(df["annee"].min()), ANNEE_REFERENCE),
               "km_max": int(df["kilometrage"].max()),
               "cv": (int(df["puissance_fiscale"].min()), int(df["puissance_fiscale"].max()))},
}, SORTIE)
print(f"Modèle sauvegardé : {SORTIE}")