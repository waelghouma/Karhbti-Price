
import os
import unittest

from unittest.mock import patch

import httpx

from chatbot.api import load_catalog

from chatbot.chatbot import (
    create_state,
    process_message,
)

from chatbot.llm_extractor import (
    extract_with_llm,
    validate_llm_features,
    extract_features_hybrid,
)


class TestLLMExtractor(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()

    # Test 1 : validation complete

    def test_valid_features(self):

        raw = {
            "marque": "renault",
            "modele": "clio",
            "annee": 2017,
            "kilometrage": 110000,
            "carburant": "essence",
            "boite": "manuelle",
            "puissance_fiscale": 5,
            "ville": "sfax",
        }

        result = validate_llm_features(
            raw, self.catalog
        )

        self.assertEqual(result, raw)

    # Test 2 : valeurs numeriques incorrectes

    def test_invalid_numeric_values(self):

        raw = {
            "marque": "renault",
            "modele": "clio",
            "annee": 2050,
            "kilometrage": 900000,
            "puissance_fiscale": 80,
        }

        result = validate_llm_features(
            raw, self.catalog
        )

        self.assertNotIn("annee", result)
        self.assertNotIn("kilometrage", result)
        self.assertNotIn("puissance_fiscale", result)

    # Test 3 : marque et modele incompatibles

    def test_invalid_model(self):

        raw = {
            "marque": "renault",
            "modele": "golf",
            "annee": 2020,
        }

        result = validate_llm_features(
            raw, self.catalog
        )

        self.assertEqual(
            result["marque"], "renault"
        )

        self.assertNotIn("modele", result)

    # Test 4 : informations manquantes

    def test_missing_features(self):

        raw = {
            "marque": "peugeot",
            "modele": "208",
            "annee": 2020,
        }

        result = validate_llm_features(
            raw, self.catalog
        )

        self.assertEqual(result, raw)

        self.assertNotIn("kilometrage", result)

    # Test 5 : valeurs qualitatives inconnues

    def test_unknown_values(self):

        raw = {
            "marque": "unknown_brand",
            "modele": "unknown_model",
            "ville": "unknown_city",
            "carburant": "unknown_fuel",
        }

        result = validate_llm_features(
            raw, self.catalog
        )

        self.assertEqual(result, {})

    # Test 6 : absence de cle API

    def test_missing_api_key(self):

        with patch.dict(os.environ, {}, clear=True):

            result = extract_with_llm(
                "Peugeot 208 de 2020"
            )

        self.assertEqual(result, {})

    # Test 7 : indisponibilite de Gemini

    def test_api_timeout(self):

        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "fake-test-key"},
        ):

            with patch(
                "chatbot.llm_extractor.httpx.post",
                side_effect=httpx.ReadTimeout(
                    "Test timeout"
                ),
            ):

                result = extract_with_llm(
                    "Renault Clio de 2017"
                )

        self.assertEqual(result, {})

    # Test 8 : fallback Regex

    def test_regex_fallback(self):

        with patch(
            "chatbot.llm_extractor.extract_with_llm",
            return_value={},
        ):

            result = extract_features_hybrid(
                "Je possede une Peugeot de 2020",
                self.catalog,
            )

        self.assertEqual(
            result["marque"], "peugeot"
        )

        self.assertEqual(
            result["annee"], 2020
        )

    # Test 9 : extraction hybride avec LLM simule

    def test_hybrid_extraction(self):

        expected = {
            "marque": "peugeot",
            "modele": "208",
            "annee": 2020,
        }

        with patch(
            "chatbot.llm_extractor.extract_with_llm",
            return_value=expected,
        ):

            result = extract_features_hybrid(
                "Je possede une Peugeot 208 de 2020",
                self.catalog,
            )

        self.assertEqual(result, expected)

    # Test 10 : detection des champs manquants

    def test_conversation_missing_fields(self):

        state = create_state()

        with patch(
            "chatbot.llm_extractor.extract_with_llm",
            return_value={
                "marque": "peugeot",
                "modele": "208",
                "annee": 2020,
            },
        ):

            reply, features = process_message(
                "Peugeot 208 de 2020",
                state,
                self.catalog,
            )

        self.assertEqual(
            state["pending"], "kilometrage"
        )

        self.assertFalse(state["completed"])

        self.assertIsNone(features)

    # Test 11 : conversation complete

    def test_complete_conversation(self):

        state = create_state()

        messages = [
            "Peugeot 208 de 2020",
            "85000",
            "essence",
            "manuelle",
            "5",
            "Sfax",
        ]

        with patch(
            "chatbot.llm_extractor.extract_with_llm",
            return_value={
                "marque": "peugeot",
                "modele": "208",
                "annee": 2020,
            },
        ):

            for message in messages:

                reply, features = process_message(
                    message,
                    state,
                    self.catalog,
                )

        self.assertTrue(state["completed"])

        self.assertIsNone(state["pending"])

        self.assertEqual(len(features), 8)

        self.assertEqual(
            features["kilometrage"], 85000
        )

    # Test 12 : redemarrage de la conversation

    def test_restart_conversation(self):

        state = create_state()

        state["features"] = {
            "marque": "peugeot",
            "modele": "208",
        }

        state["pending"] = "annee"

        process_message(
            "recommencer",
            state,
            self.catalog,
        )

        self.assertEqual(state, create_state())


if __name__ == "__main__":
    unittest.main()
