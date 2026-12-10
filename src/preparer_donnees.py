"""data/data.csv (brut)  ->  data/data_karhbti_pret.csv

Règles  :
  * aucune ligne supprimée (len(sortie) == len(entrée)), aucune ligne modifiée "au cas par cas" ;
  * 9 variables X (marque, modele, annee, age, kilometrage, carburant, boite,
    puissance_fiscale, ville) + la cible prix, rien d'autre ;
  * 0 valeur manquante, UTF-8 ;
  * les mêmes fonctions servent à l'entraînement ET à predict(), pour que le
    chatbot envoie des saisies brutes et que le modèle reçoive exactement les mêmes
    valeurs qu'à l'entraînement.
"""
import json
import re
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

RACINE = Path(__file__).resolve().parents[1]
BRUT = RACINE / "data" / "data.csv"
PRET = RACINE / "data" / "data_karhbti_pret.csv"
RAPPORT = RACINE / "results" / "rapport_qualite.json"

ANNEE_REFERENCE = 2026
CAT = ["marque", "modele", "carburant", "boite", "ville"]
NUM = ["annee", "age", "kilometrage", "puissance_fiscale"]
FEATURES = ["marque", "modele", "annee", "age", "kilometrage",
            "carburant", "boite", "puissance_fiscale", "ville"]   # ordre du guide
CIBLE = "prix"



# 1 Nettoyage 
def _texte(valeur):
    """minuscules, espaces nettoyés ('  Tunis ' -> 'tunis')."""
    return re.sub(r"\s+", " ", str(valeur)).strip().lower()


def nettoyer_modele(modele, marque):
    texte = str(modele).lower().replace(".", " ").strip()
    texte = texte.removeprefix(str(marque).lower()).strip()
    mots = texte.split()
    if not mots:
        return "inconnu"
    if mots[:2] == ["range", "rover"]:
        return " ".join(mots[:3])
    if mots[0] in {"classe", "serie", "série", "grand", "land", "model", "amg"}:
        return " ".join(mots[:2])
    return mots[0]


def _normaliser_categories(df):
    for col in ["marque", "carburant", "boite", "ville"]:
        df[col] = df[col].map(_texte)
    df["carburant"] = df["carburant"].replace("hybride essence", "hybride")  
    df["boite"] = df["boite"].replace("non renseigné", "inconnu")
    df["modele"] = [nettoyer_modele(m, ma) for m, ma in zip(df["modele"], df["marque"])]
    return df


def preparer(brut):
    """Brut -> table prête (mêmes lignes, mêmes index, 9 variables + prix)."""
    df = brut.copy()
    df = _normaliser_categories(df)
    for col in ["annee", "kilometrage", "puissance_fiscale"]:
        df[col] = pd.to_numeric(df[col], errors="raise")
    df["age"] = (ANNEE_REFERENCE - df["annee"]).clip(lower=0)
    df[CIBLE] = pd.to_numeric(df[CIBLE], errors="raise").astype(float)
    return df[FEATURES + [CIBLE]]


# 2. Entrée du chatbot 
def preparer_entree(features):
    """dict brut du chatbot -> DataFrame d'une ligne prêt pour pipeline.predict().

    Accepte "Peugeot" / "208 Allure" / "Essence" / "Manuelle" / "Tunis"...
    `age` est calculé s'il est absent ; `boite` vide devient 'inconnu'.
    """
    requis = ["marque", "modele", "annee", "kilometrage", "carburant", "puissance_fiscale", "ville"]
    manquants = [c for c in requis if features.get(c) in (None, "")]
    if manquants:
        raise ValueError(f"Variables obligatoires manquantes : {manquants}")
    ligne = {c: features.get(c) for c in ["marque", "modele", "annee", "kilometrage",
                                          "carburant", "boite", "puissance_fiscale", "ville"]}
    if ligne["boite"] in (None, ""):
        ligne["boite"] = "Non renseigné"
    df = pd.DataFrame([ligne])
    for col in ["annee", "kilometrage", "puissance_fiscale"]:
        df[col] = pd.to_numeric(df[col], errors="raise")
    df = _normaliser_categories(df)
    df["age"] = (ANNEE_REFERENCE - df["annee"]).clip(lower=0) if features.get("age") is None \
        else pd.to_numeric(features["age"])
    return df[FEATURES]


# 3. Contrôles : erreurs bloquantes + anomalies signalées
def controler(brut, pret):
    assert len(pret) == len(brut), "Des lignes ont été perdues"
    assert list(pret.columns) == FEATURES + [CIBLE], "Colonnes inattendues"
    assert pret.isna().sum().sum() == 0, "Valeurs manquantes"
    assert (pret[CIBLE] > 0).all(), "Prix <= 0"
    assert pret["annee"].between(1950, ANNEE_REFERENCE).all(), "Année hors plage"
    assert (pret["kilometrage"] >= 0).all(), "Kilométrage négatif"
    assert (pret["puissance_fiscale"] > 0).all(), "Puissance fiscale <= 0"


def rapport_qualite(pret):
    vc_carb = pret["carburant"].value_counts()
    return {
        "lignes": int(len(pret)),
        "manquants": int(pret.isna().sum().sum()),
        "modeles_distincts": int(pret["modele"].nunique()),
        "modeles_vus_une_fois": int((pret["modele"].map(pret["modele"].value_counts()) == 1).sum()),
        "km_valeur_plafond_ou_factice(500000/111111/123456)": int(pret["kilometrage"].isin([500000, 111111, 123456]).sum()),
        "voitures_recentes(>=2024)_avec_km>150000": int(((pret["annee"] >= 2024) & (pret["kilometrage"] > 150000)).sum()),
        "annee<1990": int((pret["annee"] < 1990).sum()),
        "puissance_fiscale>25": int((pret["puissance_fiscale"] > 25).sum()),
        "boite_inconnue": int((pret["boite"] == "inconnu").sum()),
        "carburants_rares(<10 lignes)": {k: int(v) for k, v in vc_carb[vc_carb < 10].items()},
        "prix": {k: float(v) for k, v in pret[CIBLE].describe().round(0).items()},
    }


def point_de_controle(pret):
    X, y = pret[FEATURES], pret[CIBLE]
    _, X_te, _, y_te = train_test_split(X, y, test_size=0.2, random_state=42)
    return len(y_te), round(float(y_te.mean()), 2)


def lire_brut(chemin):
    for enc in ("utf-8", "cp1252"):
        try:
            return pd.read_csv(chemin, sep=";", encoding=enc)
        except UnicodeDecodeError:
            continue
    raise ValueError("Encodage du fichier brut non reconnu")


def main():
    brut = lire_brut(BRUT)
    pret = preparer(brut)
    controler(brut, pret)
    pret.to_csv(PRET, sep=";", index=False, encoding="utf-8")
    RAPPORT.parent.mkdir(exist_ok=True)
    rapport = rapport_qualite(pret)
    RAPPORT.write_text(json.dumps(rapport, indent=2, ensure_ascii=False), encoding="utf-8")
    n, moy = point_de_controle(pret)
    print(f"{PRET.name} : {len(pret)} lignes, {pret.shape[1]} colonnes, 0 manquant")
    print(json.dumps(rapport, indent=2, ensure_ascii=False))
    print(f"Point de contrôle : len(y_test)={n} (attendu 943), moyenne y_test={moy}")


if __name__ == "__main__":
    main()
