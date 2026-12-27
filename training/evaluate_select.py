import json
import shutil

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.model_selection import cross_val_predict

from training.ml_common import CV, ROOT, load_split, metrics

BASELINE = "linear_regression"
CANDIDATS = ["random_forest", "xgboost"]
FICHIERS = {"linear_regression": "model_linear.joblib",
            "random_forest": "model_rf.joblib",
            "xgboost": "model_xgb.joblib"}

SEUIL_GAIN_MAE = 10.0    
SEUIL_MAPE = 15.0         
NIVEAU_FOURCHETTE = 0.80  
N_BOOTSTRAP = 2000

SORTIE = ROOT / "results" / "evaluation"


def lire_metriques(nom):
    chemin = ROOT / "results" / f"metrics_{nom}.json"
    if not chemin.exists():
        raise SystemExit(f"Métriques introuvables : {chemin}")
    return json.loads(chemin.read_text(encoding="utf-8"))


def charger_modele(nom, obligatoire):
    chemin = ROOT / "models" / FICHIERS[nom]
    if chemin.exists():
        return joblib.load(chemin)
    if obligatoire:
        raise SystemExit(f"Modèle introuvable : {chemin}\n"
                         f"Récupérez-le (git pull) ou lancez son script d'entraînement.")
    print(f"[attention] {chemin.name} absent : vérification de cohérence ignorée pour {nom}.")
    return None


def verifier_coherence(nom, modele, X_test, y_test, stockees):
    """Le fichier .joblib doit redonner les métriques du fichier .json."""
    recalculees = metrics(y_test, modele.predict(X_test))
    if abs(recalculees["mae"] - stockees["mae"]) > 1:
        print(f"[attention] {nom} : MAE recalculée {recalculees['mae']} "
              f"différente de {stockees['mae']} (modèle et métriques de versions différentes ?)")


def intervalle_bootstrap(y, pred_base, pred_best, n=N_BOOTSTRAP, seed=42):
    """IC à 95 % du gain de MAE (%) et de la MAPE (%), par rééchantillonnage du test."""
    rng = np.random.default_rng(seed)
    err_base, err_best = np.abs(y - pred_base), np.abs(y - pred_best)
    ape_best = err_best / y
    idx = rng.integers(0, len(y), (n, len(y)))
    gains = (1 - err_best[idx].mean(axis=1) / err_base[idx].mean(axis=1)) * 100
    mapes = ape_best[idx].mean(axis=1) * 100
    return np.percentile(gains, [2.5, 97.5]), np.percentile(mapes, [2.5, 97.5])


def erreurs_par_segment(X_train, X_test, y_test, pred):
    d = X_test.copy()
    d["reel"], d["err"], d["ape"] = y_test.values, np.abs(y_test.values - pred), np.abs(y_test.values - pred) / y_test.values * 100
    d["Gamme de prix"] = pd.cut(d["reel"], [0, 25e3, 45e3, 75e3, 150e3, np.inf],
                                labels=["< 25k", "25-45k", "45-75k", "75-150k", "> 150k"])
    d["Année"] = pd.cut(d["annee"], [0, 2009, 2014, 2019, 2022, 3000],
                        labels=["<= 2009", "2010-14", "2015-19", "2020-22", "2023+"])
    freq = d["modele"].map(X_train["modele"].value_counts()).fillna(0)
    d["Fréquence du modèle"] = pd.cut(freq, [-1, 4, 19, np.inf], labels=["< 5", "5-19", ">= 20"])
    grandes = d["marque"].value_counts()
    d["Marque"] = d["marque"].where(d["marque"].map(grandes) >= 20, "autres (< 20)")
    lignes = []
    for seg in ["Gamme de prix", "Année", "Fréquence du modèle", "Marque", "carburant"]:
        g = d.groupby(seg, observed=True).agg(n=("err", "size"), mae=("err", "mean"), mape=("ape", "mean"))
        g.insert(0, "segment", seg)
        lignes.append(g.reset_index().rename(columns={seg: "groupe"})[["segment", "groupe", "n", "mae", "mape"]])
    return pd.concat(lignes).round(1)


def graphique_reel_vs_predit(y, pred, titre, chemin):
    plt.figure(figsize=(6.5, 6.5))
    plt.scatter(y, pred, s=10, alpha=0.4)
    bornes = [y.min(), y.max()]
    plt.plot(bornes, bornes, "k--", label="prédiction parfaite")
    plt.xscale("log"); plt.yscale("log")
    plt.xlabel("Prix réel (DT)"); plt.ylabel("Prix prédit (DT)")
    plt.title(titre); plt.legend(); plt.tight_layout()
    plt.savefig(chemin, dpi=150); plt.close()


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    stock = {nom: lire_metriques(nom) for nom in [BASELINE, *CANDIDATS]}

    if len({m["split_fingerprint"] for m in stock.values()}) != 1:
        raise SystemExit("Empreintes différentes : les modèles n'ont pas les mêmes données.")
    if any("cv_mae" not in stock[n] for n in CANDIDATS):
        raise SystemExit("cv_mae manquante pour un candidat : refaites son entraînement.")

    
    tableau = pd.DataFrame(stock).T[["mae", "rmse", "r2", "mape", "cv_mae"]]
    tableau["gain_mae_vs_baseline_%"] = ((1 - tableau["mae"] / tableau.loc[BASELINE, "mae"]) * 100).round(1)
    tableau.to_csv(ROOT / "results" / "comparaison_modeles.csv")
    print(tableau.to_string(), "\n")

    # Choix : MAE en validation croisée
    gagnant = min(CANDIDATS, key=lambda n: stock[n]["cv_mae"])

    X_train, X_test, y_train, y_test = load_split()
    modeles = {BASELINE: charger_modele(BASELINE, True), gagnant: charger_modele(gagnant, True)}
    for autre in CANDIDATS:
        if autre not in modeles:
            modeles[autre] = charger_modele(autre, False)
    for nom, m in modeles.items():
        if m is not None:
            verifier_coherence(nom, m, X_test, y_test, stock[nom])

    y = y_test.to_numpy(dtype=float)
    pred_base = modeles[BASELINE].predict(X_test)
    pred_best = modeles[gagnant].predict(X_test)

    gain = (1 - stock[gagnant]["mae"] / stock[BASELINE]["mae"]) * 100
    (gain_lo, gain_hi), (mape_lo, mape_hi) = intervalle_bootstrap(y, pred_base, pred_best)
    ok_mae, ok_mape = gain >= SEUIL_GAIN_MAE, stock[gagnant]["mape"] < SEUIL_MAPE
    print(f"Meilleur modèle (MAE en validation croisée) : {gagnant}")
    print(f"Gain de MAE vs baseline : {gain:.1f} %  IC95 [{gain_lo:.1f} ; {gain_hi:.1f}]  "
          f"(seuil {SEUIL_GAIN_MAE:.0f} % : {'OK' if ok_mae else 'NON'})")
    print(f"MAPE test : {stock[gagnant]['mape']} %  IC95 [{mape_lo:.1f} ; {mape_hi:.1f}]  "
          f"(seuil {SEUIL_MAPE:.0f} % : {'OK' if ok_mape else 'NON'})\n")

    # Marge de la fourchette
    oof = cross_val_predict(modeles[gagnant], X_train, y_train, cv=CV, n_jobs=-1)
    marge = float(np.quantile(np.abs(y_train - oof) / oof, NIVEAU_FOURCHETTE))
    couverture = float(np.mean(np.abs(y - pred_best) / pred_best <= marge))
    print(f"Marge de fourchette : ± {marge * 100:.1f} %  -> couverture mesurée sur le test : "
          f"{couverture * 100:.1f} % (visée {NIVEAU_FOURCHETTE * 100:.0f} %)\n")

    segments = erreurs_par_segment(X_train, X_test, y_test, pred_best)
    segments.to_csv(SORTIE / "erreurs_par_segment.csv", index=False, encoding="utf-8-sig")
    graphique_reel_vs_predit(y, pred_best, f"{gagnant} : prix réels et prédits (test)",
                             SORTIE / "reel_vs_predit.png")
    print(segments.to_string(index=False), "\n")

    shutil.copy(ROOT / "models" / FICHIERS[gagnant], ROOT / "models" / "best_pipeline.joblib")
    meta = {"modele": gagnant, "baseline": BASELINE,
            "mae": stock[gagnant]["mae"], "mape": stock[gagnant]["mape"],
            "gain_mae_pct": round(gain, 2),
            "gain_mae_ic95": [round(gain_lo, 2), round(gain_hi, 2)],
            "mape_ic95": [round(mape_lo, 2), round(mape_hi, 2)],
            "critere_mae_ok": bool(ok_mae), "critere_mape_ok": bool(ok_mape),
            "marge_pct": round(marge * 100, 2), "couverture_test_pct": round(couverture * 100, 1)}
    (ROOT / "results" / "model_metadata.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Enregistré : models/best_pipeline.joblib, results/model_metadata.json")


if __name__ == "__main__":
    main()