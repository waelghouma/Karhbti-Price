from pathlib import Path
import sys
import json
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "best_pipeline.joblib"
CALIBRATION_PATH = ROOT / "results" / "calibration_intervalle.json"
METADATA_PATH = ROOT / "results" / "model_metadata.json"
MARGE_DEFAUT_PCT = 22.45  # marge qui encadre ~80 % des prix réels

sys.path.insert(0, str(ROOT / "src"))
from explain_shap import Explicateur

FEATURES = [
    "marque",
    "modele",
    "annee",
    "kilometrage",
    "carburant",
    "boite",
    "puissance_fiscale",
    "ville",
]


def _lire_marge():
    """Lit la marge relative (ex. 22.45 -> 0.2245) dans model_metadata.json."""
    try:
        with open(METADATA_PATH, "r", encoding="utf-8") as f:
            return float(json.load(f).get("marge_pct", MARGE_DEFAUT_PCT)) / 100
    except (FileNotFoundError, ValueError, json.JSONDecodeError):
        return MARGE_DEFAUT_PCT / 100


class PricePredictor:

    def __init__(self):
        self.model = joblib.load(MODEL_PATH)

        with open(CALIBRATION_PATH, "r", encoding="utf-8") as f:
            self.calibration = json.load(f)

        self.marge = _lire_marge()
        self.explainer = Explicateur(str(MODEL_PATH))

    def predict(self, features):
        if set(features.keys()) != set(FEATURES):
            raise ValueError(f"Les variables attendues sont : {FEATURES}")

        X = pd.DataFrame([features], columns=FEATURES)

        prix = float(self.model.predict(X)[0])
        mae = float(self.calibration["mae"])

        borne_basse = prix * (1 - self.marge)
        borne_haute = prix * (1 + self.marge)

        facteurs = self.explainer.facteurs(X, prix, n=3)

        return {
            "prix": round(prix, 2),
            "borne_basse": round(borne_basse, 2),
            "borne_haute": round(borne_haute, 2),
            "mae": round(mae, 2),
            "facteurs": facteurs,
        }


_predictor = None


def predict(features):
    global _predictor

    if _predictor is None:
        _predictor = PricePredictor()

    return _predictor.predict(features)


def verdict(prix_annonce, resultat):
    """Compare le prix d'une annonce à la fourchette estimée (US29).

    Renvoie "avantageux", "correct" ou "eleve" et l'écart en % avec le prix estimé.
    """
    if prix_annonce <= 0:
        raise ValueError("Le prix de l'annonce doit être positif.")

    if prix_annonce < resultat["borne_basse"]:
        code = "avantageux"
    elif prix_annonce > resultat["borne_haute"]:
        code = "eleve"
    else:
        code = "correct"

    ecart_pct = (prix_annonce - resultat["prix"]) / resultat["prix"] * 100
    return {"verdict": code, "ecart_pct": round(ecart_pct, 1)}