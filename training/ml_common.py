
from pathlib import Path
import hashlib
import json

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import KFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "data_karhbti_model_ready.csv"

CAT = ["marque", "modele", "carburant", "boite", "ville"]
NUM = ["annee", "kilometrage", "puissance_fiscale"]
FEATURES = CAT + NUM
TARGET = "prix"

RANDOM_STATE = 42
TEST_SIZE = 0.20
CV = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)


def load_split():
    if not DATA.exists():
        raise FileNotFoundError(f"Fichier introuvable : {DATA}")

    df = pd.read_csv(DATA, sep=";", encoding="utf-8-sig")

    required = FEATURES + [TARGET]
    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Colonnes absentes : {missing}")

    df = df[required].copy()

    for col in CAT:
        df[col] = df[col].replace(r"^\s*$", np.nan, regex=True)

    for col in NUM + [TARGET]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df[col] = df[col].replace([np.inf, -np.inf], np.nan)

    if df[TARGET].isna().any() or (df[TARGET] <= 0).any():
        raise ValueError("La cible prix contient des valeurs invalides.")

    X = df[FEATURES]
    y = df[TARGET]

    return train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE
    )


def build_preprocessor(scale_numeric=False):
    numeric_steps = [
        ("imputer", SimpleImputer(strategy="median"))
    ]

    if scale_numeric:
        numeric_steps.append(("scaler", StandardScaler()))

    numeric_pipe = Pipeline(numeric_steps)

    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(
            strategy="constant",
            fill_value="inconnu"
        )),
        ("onehot", OneHotEncoder(handle_unknown="ignore"))
    ])

    return ColumnTransformer([
        ("cat", categorical_pipe, CAT),
        ("num", numeric_pipe, NUM)
    ])


def build_model(estimator, scale_numeric=False):
    pipe = Pipeline([
        ("preprocessor", build_preprocessor(scale_numeric)),
        ("model", estimator)
    ])

    return TransformedTargetRegressor(
        regressor=pipe,
        func=np.log1p,
        inverse_func=np.expm1
    )


def metrics(y_true, y_pred):
    from sklearn.metrics import (
        mean_absolute_error,
        mean_squared_error,
        r2_score
    )

    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(np.asarray(y_pred, dtype=float), 0)

    return {
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 2),
        "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
        "r2": round(float(r2_score(y_true, y_pred)), 4),
        "mape": round(
            float(np.mean(np.abs((y_true - y_pred) / y_true)) * 100),
            2
        )
    }


def split_fingerprint(split):
    h = hashlib.sha256()

    for obj in split:
        h.update(pd.util.hash_pandas_object(obj).values.tobytes())

    return h.hexdigest()[:16]


def save_results(name, filename, model, split, params=None, cv_mae=None):
    X_train, X_test, y_train, y_test = split

    result = metrics(y_test, model.predict(X_test))
    result["split_fingerprint"] = split_fingerprint(split)
    result["params"] = params or {}

    if cv_mae is not None:
        result["cv_mae"] = round(float(cv_mae), 2)

    (ROOT / "models").mkdir(exist_ok=True)
    (ROOT / "results").mkdir(exist_ok=True)

    joblib.dump(
        model,
        ROOT / "models" / filename,
        compress=3
    )

    (ROOT / "results" / f"metrics_{name}.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(name, result)
