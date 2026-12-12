
from pathlib import Path
import json
import joblib
import numpy as np

from ml_common import ROOT, load_split

MODEL_PATH = ROOT / "models" / "model_xgb.joblib"
OUTPUT_PATH = ROOT / "results" / "calibration_intervalle.json"


def main():
    X_train, X_test, y_train, y_test = load_split()

    model = joblib.load(MODEL_PATH)

    y_pred_test = model.predict(X_test)

    mae = np.mean(np.abs(np.asarray(y_test) - y_pred_test))

    borne_basse = np.maximum(0, y_pred_test - mae)
    borne_haute = y_pred_test + mae

    couverture = np.mean(
        (y_test >= borne_basse) &
        (y_test <= borne_haute)
    ) * 100

    largeur_moyenne = np.mean(borne_haute - borne_basse)

    resultat = {
        "methode": "Intervalle base sur le MAE",
        "mae": round(float(mae), 2),
        "couverture_test_pct": round(float(couverture), 2),
        "largeur_moyenne_test_dt": round(float(largeur_moyenne), 2)
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(resultat, f, indent=4, ensure_ascii=False)

    print("Calcul de la fourchette termine.")
    print(f"MAE : {mae:.2f} DT")
    print(f"Couverture test : {couverture:.2f}%")
    print(f"Largeur moyenne : {largeur_moyenne:.2f} DT")
    print(f"Fichier sauvegarde : {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
