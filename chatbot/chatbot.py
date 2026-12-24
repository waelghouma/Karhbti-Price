
import re
import unicodedata

from chatbot.llm_extractor import extract_features_hybrid


FIELD_ORDER = (
    "marque",
    "modele",
    "annee",
    "kilometrage",
    "carburant",
    "boite",
    "puissance_fiscale",
    "ville",
)


FIELD_NAMES = {
    "fr": {
        "marque": "la marque",
        "modele": "le modèle",
        "annee": "l'année",
        "kilometrage": "le kilométrage",
        "carburant": "le carburant",
        "boite": "la boîte de vitesses",
        "puissance_fiscale": "la puissance fiscale",
        "ville": "la ville",
    },
    "en": {
        "marque": "the make",
        "modele": "the model",
        "annee": "the year",
        "kilometrage": "the mileage",
        "carburant": "the fuel type",
        "boite": "the transmission",
        "puissance_fiscale": "the fiscal horsepower",
        "ville": "the city",
    },
}


ALIASES = {
    "marque": {
        "mercedes": "mercedes benz",
        "vw": "volkswagen",
    },
    "carburant": {
        "gas": "essence",
        "gasoline": "essence",
        "petrol": "essence",
        "electric": "electrique",
        "electricity": "electrique",
        "ev": "electrique",
        "hybrid": "hybride",
    },
    "boite": {
        "auto": "automatique",
        "automatic": "automatique",
        "automatic transmission": "automatique",
        "manual": "manuelle",
        "manual transmission": "manuelle",
        "unknown": "inconnu",
    },
}


def _normalize(value):
    value = unicodedata.normalize(
        "NFKD", str(value).strip().lower()
    )

    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    return re.sub(
        r"[^a-z0-9]+", " ", value
    ).strip()


def _contains_value(text, value):
    normalized = _normalize(value)

    if not normalized:
        return False

    return re.search(
        r"(?<![a-z0-9])"
        + re.escape(normalized)
        + r"(?![a-z0-9])",
        text,
    ) is not None


def _find_value(
    text,
    values,
    aliases=None,
    allow_numeric=False,
):
    normalized_text = _normalize(text)

    candidates = sorted(
        values,
        key=lambda value: len(_normalize(value)),
        reverse=True,
    )

    for value in candidates:

        normalized_value = _normalize(value)

        if (
            not allow_numeric
            and normalized_value.isdigit()
        ):
            continue

        if _contains_value(
            normalized_text, normalized_value
        ):
            return value

    for alias, value in (aliases or {}).items():

        if _contains_value(normalized_text, alias):

            matching_value = next(
                (
                    candidate
                    for candidate in values
                    if _normalize(candidate)
                    == _normalize(value)
                ),
                None,
            )

            if matching_value is not None:
                return matching_value

    return None


def _number_candidates(text):

    pattern = (
        r"(?<!\d)\d{1,3}"
        r"(?:[ .,\u00a0]\d{3})+|\d+"
    )

    return [
        int(
            re.sub(
                r"[ .,\u00a0]",
                "",
                match.group(0),
            )
        )
        for match in re.finditer(pattern, text)
    ]


def _in_range(field, value, catalog):

    bounds = catalog["bounds"]

    if field == "annee":
        return (
            bounds["annee_min"]
            <= value
            <= bounds["annee_max"]
        )

    if field == "kilometrage":
        return 0 <= value <= bounds["km_max"]

    if field == "puissance_fiscale":
        return (
            bounds["cv_min"]
            <= value
            <= bounds["cv_max"]
        )

    return False


# Extraction classique avec Regex

def extract_features(
    message,
    catalog,
    existing_features=None,
    pending=None,
):

    existing_features = existing_features or {}
    extracted = {}

    marque = _find_value(
        message,
        catalog["marques"],
        aliases=ALIASES["marque"],
    )

    if marque:
        extracted["marque"] = marque

    active_marque = (
        marque or existing_features.get("marque")
    )

    if active_marque:

        modeles = catalog["modeles"].get(
            active_marque, []
        )

        modele = _find_value(
            message,
            modeles,
            allow_numeric=pending == "modele",
        )

        if modele:
            extracted["modele"] = modele

    for field, key in (
        ("carburant", "carburants"),
        ("boite", "boites"),
        ("ville", "villes"),
    ):

        value = _find_value(
            message,
            catalog[key],
            aliases=ALIASES.get(field),
        )

        if value:
            extracted[field] = value

    normalized_message = _normalize(message)

    year_candidates = re.findall(
        r"(?<!\d)(?:19|20)\d{2}(?!\d)",
        normalized_message,
    )

    for candidate in year_candidates:

        year = int(candidate)

        if _in_range("annee", year, catalog):

            extracted["annee"] = year
            break

    mileage_match = re.search(
        r"(?<!\d)(\d{1,3}"
        r"(?:[ .,\u00a0]\d{3})+|\d+)"
        r"\s*(?:km|kms|kilometres?|kilometers?)\b",
        normalized_message,
    )

    if mileage_match:

        mileage = int(
            re.sub(
                r"[ .,\u00a0]",
                "",
                mileage_match.group(1),
            )
        )

        if _in_range(
            "kilometrage", mileage, catalog
        ):
            extracted["kilometrage"] = mileage

    cv_match = re.search(
        r"(?<!\d)(\d{1,2})"
        r"\s*(?:cv|ch\b|chevaux)\b",
        normalized_message,
    )

    if cv_match:

        horsepower = int(cv_match.group(1))

        if _in_range(
            "puissance_fiscale",
            horsepower,
            catalog,
        ):
            extracted["puissance_fiscale"] = horsepower

    if pending in (
        "annee",
        "kilometrage",
        "puissance_fiscale",
    ):

        candidates = _number_candidates(
            normalized_message
        )

        if pending == "annee":

            candidates = [
                value for value in candidates
                if 1000 <= value <= 9999
            ]

        elif pending == "kilometrage" and candidates:

            candidates = [candidates[-1]]

        elif (
            pending == "puissance_fiscale"
            and candidates
        ):

            candidates = [candidates[-1]]

        for value in candidates:

            if _in_range(pending, value, catalog):

                extracted[pending] = value
                break

    return extracted


# Creation de l'etat de conversation

def create_state():

    return {
        "features": {},
        "pending": "marque",
        "completed": False,
    }


# Message d'introduction

def introduction(language):

    if language == "en":

        return (
            "Hello! I'll ask you a few questions "
            "to estimate your car. "
            "You can also describe your car in "
            "a single message. "
            "Type **back** to return to the previous "
            "question or **restart** to start over "
            "at any time.\n\n"
            "What is your car's **make**?"
        )

    return (
        "Bonjour ! Je vais vous poser quelques "
        "questions pour estimer votre voiture. "
        "Vous pouvez aussi décrire votre voiture "
        "dans un seul message. "
        "Écrivez **retour** pour revenir à la "
        "question précédente ou **recommencer** "
        "pour tout reprendre.\n\n"
        "Quelle est la **marque** de votre voiture ?"
    )


# Questions pour les informations manquantes

def _question(field, catalog, language):

    if language == "en":

        questions = {
            "marque": (
                "What is the car's make? "
                "(for example, Toyota or Peugeot)"
            ),

            "modele": "What is the model?",

            "annee": (
                "What year is the car? "
                f"Enter a year between "
                f"{catalog['bounds']['annee_min']} "
                f"and {catalog['bounds']['annee_max']}."
            ),

            "kilometrage": (
                "What is the mileage in km? "
                f"Enter a value from 0 to "
                f"{catalog['bounds']['km_max']}."
            ),

            "carburant": (
                "What is the fuel type? "
                "(for example, diesel, essence, or hybrid)"
            ),

            "boite": (
                "What is the transmission? "
                "(automatic, manual, or unknown)"
            ),

            "puissance_fiscale": (
                "What is the fiscal horsepower (CV)? "
                f"Enter a value from "
                f"{catalog['bounds']['cv_min']} "
                f"to {catalog['bounds']['cv_max']}."
            ),

            "ville": (
                "In which city is the car located?"
            ),
        }

    else:

        questions = {
            "marque": (
                "Quelle est la marque ? "
                "(par exemple Toyota ou Peugeot)"
            ),

            "modele": "Quel est le modèle ?",

            "annee": (
                "Quelle est l'année du véhicule ? "
                f"Entrez une année entre "
                f"{catalog['bounds']['annee_min']} "
                f"et {catalog['bounds']['annee_max']}."
            ),

            "kilometrage": (
                "Quel est le kilométrage en km ? "
                f"Entrez une valeur entre 0 et "
                f"{catalog['bounds']['km_max']}."
            ),

            "carburant": (
                "Quel est le carburant ? "
                "(par exemple diesel, essence ou hybride)"
            ),

            "boite": (
                "Quelle est la boîte de vitesses ? "
                "(automatique, manuelle ou inconnu)"
            ),

            "puissance_fiscale": (
                "Quelle est la puissance fiscale en CV ? "
                f"Entrez une valeur entre "
                f"{catalog['bounds']['cv_min']} "
                f"et {catalog['bounds']['cv_max']}."
            ),

            "ville": (
                "Dans quelle ville se trouve le véhicule ?"
            ),
        }

    return questions[field]


def _unrecognized_message(field, language):

    field_name = FIELD_NAMES[language][field]

    if language == "en":

        return (
            f"I couldn't identify {field_name} "
            "in your message. "
        )

    return (
        f"Je n'ai pas reconnu {field_name} "
        "dans votre message. "
    )


# Gestion de la conversation avec LLM + Regex

def process_message(
    message,
    state,
    catalog,
    language="fr",
):

    if language not in FIELD_NAMES:

        raise ValueError(
            "language must be 'fr' or 'en'"
        )

    command = _normalize(message)

    # Recommencer la conversation

    if command in {
        "restart",
        "start over",
        "start again",
        "new conversation",
        "nouvelle conversation",
        "recommencer",
    }:

        state.clear()
        state.update(create_state())

        return introduction(language), None

    # Revenir a la question precedente

    if command in {
        "back",
        "previous",
        "go back",
        "retour",
        "precedent",
    }:

        features = dict(state["features"])
        pending = state["pending"]

        current_index = (
            FIELD_ORDER.index(pending)
            if pending
            else len(FIELD_ORDER)
        )

        previous_index = max(
            0, current_index - 1
        )

        previous_field = FIELD_ORDER[
            previous_index
        ]

        for field in FIELD_ORDER[previous_index:]:

            features.pop(field, None)

        state["features"] = features
        state["pending"] = previous_field
        state["completed"] = False

        if current_index == 0:

            if language == "en":

                return (
                    "You're already at the first question. "
                    + _question(
                        previous_field,
                        catalog,
                        language,
                    ),
                    None,
                )

            return (
                "Vous êtes déjà à la première question. "
                + _question(
                    previous_field,
                    catalog,
                    language,
                ),
                None,
            )

        return (
            _question(
                previous_field,
                catalog,
                language,
            ),
            None,
        )

    # Conversation deja terminee

    if state["completed"]:

        if language == "en":

            return (
                "This estimate is complete. "
                "Start a new estimate to continue.",
                None,
            )

        return (
            "Cette estimation est terminée. "
            "Démarrez une nouvelle estimation "
            "pour continuer.",
            None,
        )

    features = dict(state["features"])
    previous_pending = state["pending"]

    # Nouvelle extraction hybride LLM + Regex

    extracted = extract_features_hybrid(
        message,
        catalog,
        existing_features=features,
        pending=previous_pending,
    )

    # Supprimer l'ancien modele si la marque change

    if (
        "marque" in extracted
        and extracted["marque"]
        != features.get("marque")
        and "modele" not in extracted
    ):

        features.pop("modele", None)

    features.update(extracted)

    # Identifier les informations manquantes

    missing = [
        field
        for field in FIELD_ORDER
        if field not in features
    ]

    state["features"] = features

    # Continuer le dialogue si necessaire

    if missing:

        pending = missing[0]

        state["pending"] = pending

        prefix = ""

        if (
            previous_pending == pending
            and pending not in extracted
        ):

            prefix = _unrecognized_message(
                pending,
                language,
            )

        return (
            prefix
            + _question(
                pending,
                catalog,
                language,
            ),
            None,
        )

    # Toutes les caracteristiques sont disponibles

    state["pending"] = None
    state["completed"] = True

    if language == "en":

        return (
            "Thanks! I have the details I need "
            "and will estimate the price.",
            features,
        )

    return (
        "Merci ! J'ai les informations nécessaires "
        "pour estimer le prix.",
        features,
    )
