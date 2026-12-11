
from pathlib import Path
import json
import joblib
import numpy as np

from sklearn.model_selection import cross_val_predict

from ml_common import ROOT, CV, load_split

# Modele selectionne
MODEL_PATH = ROOT / "models" / "model_xgb.joblib"

# Fichiers de sortie
OUTPUT_PATH = ROOT / "results" / "calibration_intervalle.json"

# Niveau de confiance nominal
ALPHA = 0.10


def main():
    X_train, X_test, y_train, y_test = load_split()

    model = joblib.load(MODEL_PATH)

    # Predictions croisees sur les donnees d'entrainement
    y_pred_oof = cross_val_predict(
        model,
        X_train,
        y_train,
        cv=CV,
        n_jobs=1
    )

    # Calcul des residus
    residus = np.asarray(y_train) - y_pred_oof

    # Quantiles des residus
    q_bas, q_haut = np.quantile(
        residus,
        [ALPHA / 2, 1 - ALPHA / 2]
    )

    # Verification sur le jeu de test
    y_pred_test = model.predict(X_test)

    borne_basse = np.maximum(0, y_pred_test + q_bas)
    borne_haute = np.maximum(borne_basse, y_pred_test + q_haut)

    couverture = np.mean(
        (y_test >= borne_basse) &
        (y_test <= borne_haute)
    ) * 100

    largeur_moyenne = np.mean(borne_haute - borne_basse)

    # Sauvegarde
    resultat = {
        "methode": "Quantiles des residus par validation croisee",
        "niveau_confiance": 1 - ALPHA,
        "quantile_bas": float(q_bas),
        "quantile_haut": float(q_haut),
        "nombre_observations_calibration": len(residus),
        "couverture_test_pct": round(float(couverture), 2),
        "largeur_moyenne_test_dt": round(float(largeur_moyenne), 2)
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(resultat, f, indent=4, ensure_ascii=False)

    print("Calibration terminee.")
    print(f"Quantile bas : {q_bas:.2f} DT")
    print(f"Quantile haut : {q_haut:.2f} DT")
    print(f"Couverture test : {couverture:.2f}%")
    print(f"Largeur moyenne : {largeur_moyenne:.2f} DT")
    print(f"Fichier sauvegarde : {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
