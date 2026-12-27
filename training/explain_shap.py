"""US17 : importance des variables (SHAP) sur le modèle final.

    python src/explain_shap.py                          # models/best_pipeline.joblib
    python src/explain_shap.py models/model_xgb.joblib  # modèle provisoire

Les modèles prédisent log1p(prix) : les valeurs SHAP sont donc en échelle log. Un facteur
de +0,10 correspond à environ +10 % de prix. Pour le chatbot, on les convertit en DT.
"""
import sys

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from training.ml_common import FEATURES, NUM, ROOT, load_split

SORTIE = ROOT / "results" / "evaluation"
N_MAX_GLOBAL = 600   # nb voitures du test utilisées pour le graphique global


class Explicateur:
    def __init__(self, chemin_modele):
        self.modele = joblib.load(chemin_modele)
        pipe = self.modele.regressor_
        self.pipe = pipe
        self.prep = pipe.named_steps["preprocessor"]
        estimateur = pipe.named_steps["model"]
        # XGBoost traite les zéros d'une matrice creuse comme des valeurs manquantes (c'est ainsi
        # qu'il a été entraîné) : on lui donne donc la même matrice creuse, pas une matrice dense.
        self.garder_creuse = type(estimateur).__module__.startswith("xgboost")
        self.shap = shap.TreeExplainer(estimateur)
        # Variable d'origine de chaque colonne transformée (one-hot regroupé)
        self.origine = [self._origine(n) for n in self.prep.get_feature_names_out()]

    @staticmethod
    def _origine(nom):
        nom = nom.split("__", 1)[1]
        candidats = [c for c in FEATURES if nom == c or nom.startswith(c + "_")]
        return max(candidats, key=len)

    def _matrice(self, X):
        M = self.prep.transform(X[FEATURES])
        if self.garder_creuse:
            return M
        return M.toarray() if hasattr(M, "toarray") else np.asarray(M)

    def valeurs(self, X):
        brutes = self.shap.shap_values(self._matrice(X))
        return pd.DataFrame(brutes, columns=self.origine).T.groupby(level=0).sum().T

    def verifier_additivite(self, X, tolerance=0.05):
        base = float(np.ravel(self.shap.expected_value)[0])
        reconstruit = base + self.valeurs(X).sum(axis=1).to_numpy()
        ecart = np.abs(reconstruit - self.pipe.predict(X[FEATURES]))
        return float(ecart.max()), bool(ecart.max() < tolerance)

    def facteurs(self, X, prix, n=3):
        ligne = self.valeurs(X).iloc[0]
        sortie = []
        for var in ligne.abs().sort_values(ascending=False).head(n).index:
            # Approximation : prix avec ce facteur moins prix sans ce facteur
            impact = float((prix + 1) * (1 - np.exp(-ligne[var])))
            valeur = X[var].iloc[0]
            valeur = valeur.item() if hasattr(valeur, "item") else valeur
            sortie.append({"variable": var, "valeur": valeur,
                           "impact": round(impact, 0),
                           "effet": "hausse" if impact >= 0 else "baisse"})
        return sortie

    def importance_globale(self, X):
        sv = self.valeurs(X)
        lignes = []
        for var in sv.columns:
            sens = ""
            if var in NUM:
                rho = X[var].reset_index(drop=True).corr(sv[var].reset_index(drop=True), method="spearman")
                sens = "plus la valeur est haute, plus le prix monte" if rho > 0.3 else \
                       "plus la valeur est haute, plus le prix baisse" if rho < -0.3 else "effet mixte"
            moyenne = float(sv[var].abs().mean())
            lignes.append({"variable": var, "shap_moyen_abs": round(moyenne, 4),
                           "effet_moyen_%": round((np.exp(moyenne) - 1) * 100, 1), "sens": sens})
        return pd.DataFrame(lignes).sort_values("shap_moyen_abs", ascending=False)


def graphique_global(explicateur, X, chemin):
    tableau = explicateur.importance_globale(X)
    tableau.to_csv(SORTIE / "importance_shap.csv", index=False, encoding="utf-8-sig")
    t = tableau.sort_values("shap_moyen_abs")
    plt.figure(figsize=(8, 5))
    plt.barh(t["variable"], t["effet_moyen_%"])
    plt.xlabel("Effet moyen sur le prix (± %)")
    plt.title("Importance globale des variables (SHAP)")
    plt.tight_layout(); plt.savefig(chemin, dpi=150); plt.close()
    print(tableau.to_string(index=False))


def graphique_local(explicateur, X, chemin):
    prix = float(explicateur.modele.predict(X)[0])
    sv = explicateur.valeurs(X).iloc[0]
    impacts = ((prix + 1) * (1 - np.exp(-sv))).sort_values()
    plt.figure(figsize=(8, 5))
    plt.barh([f"{v} = {X[v].iloc[0]}" for v in impacts.index], impacts.values,
             color=["tab:red" if x < 0 else "tab:green" for x in impacts.values])
    plt.xlabel("Impact approximatif sur le prix (DT)")
    plt.title(f"Prix estimé : {prix:,.0f} DT".replace(",", " "))
    plt.tight_layout(); plt.savefig(chemin, dpi=150); plt.close()


if __name__ == "__main__":
    SORTIE.mkdir(parents=True, exist_ok=True)
    chemin = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "models/best_pipeline.joblib")
    X_test = load_split()[1]
    exp = Explicateur(chemin)

    echantillon = X_test.sample(min(N_MAX_GLOBAL, len(X_test)), random_state=42)
    ecart, ok = exp.verifier_additivite(echantillon.head(50))
    print(f"Contrôle SHAP (base + somme = prédiction) : écart max {ecart:.5f} -> "
          f"{'OK' if ok else 'ANOMALIE'}\n")

    graphique_global(exp, echantillon, SORTIE / "shap_importance_globale.png")
    une_voiture = X_test.iloc[[0]]
    graphique_local(exp, une_voiture, SORTIE / "shap_exemple_prediction.png")
    prix = float(exp.modele.predict(une_voiture)[0])
    print("\nTop 3 facteurs d'une prédiction :", exp.facteurs(une_voiture, prix))