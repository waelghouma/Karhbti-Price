
from pathlib import Path
import sys
import json
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "best_pipeline.joblib"
CALIBRATION_PATH = ROOT / "results" / "calibration_intervalle.json"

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


class PricePredictor:

    def __init__(self):
        self.model = joblib.load(MODEL_PATH)

        with open(CALIBRATION_PATH, "r", encoding="utf-8") as f:
            self.calibration = json.load(f)

        self.explainer = Explicateur(str(MODEL_PATH))

    def predict(self, features):
        if set(features.keys()) != set(FEATURES):
            raise ValueError(f"Les variables attendues sont : {FEATURES}")

        X = pd.DataFrame([features], columns=FEATURES)

        prix = float(self.model.predict(X)[0])

        borne_basse = max(
            0,
            prix + self.calibration["quantile_bas"]
        )
        borne_haute = max(
            borne_basse,
            prix + self.calibration["quantile_haut"]
        )

        facteurs = self.explainer.facteurs(X, prix, n=3)

        return {
            "prix": round(prix, 2),
            "borne_basse": round(borne_basse, 2),
            "borne_haute": round(borne_haute, 2),
            "niveau_confiance": self.calibration["niveau_confiance"],
            "facteurs": facteurs,
        }


_predictor = None


def predict(features):
    global _predictor

    if _predictor is None:
        _predictor = PricePredictor()

    return _predictor.predict(features)
