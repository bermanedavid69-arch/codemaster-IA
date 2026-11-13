import unittest
from unittest.mock import patch

import expertise
from expertise import build_expertise_context, expertise_profile, search_cases


class ExpertiseTests(unittest.TestCase):
    def setUp(self):
        expertise._CASES = None
        expertise._SEMANTIC_ERROR = "disabled in deterministic unit test"
        expertise._MODEL = None
        expertise._VECTORS = None

    def test_case_corpus_is_loaded(self):
        profile = expertise_profile()
        self.assertGreaterEqual(profile["case_count"], 20)
        self.assertIn("paraphrase-multilingual-MiniLM-L12-v2", profile["semantic_model"])

    def test_search_finds_relevant_technical_case(self):
        results = search_cases("facture IDOR accès utilisateur contrôle accès objet", limit=3)
        self.assertTrue(results)
        self.assertEqual(results[0]["id"], "idor")
        self.assertEqual(results[0]["retrieval"], "lexical_fallback")

    def test_context_contains_retrieved_examples(self):
        context = build_expertise_context("certificat TLS expiré renouvellement", limit=2)
        self.assertIn("EXEMPLES TECHNIQUES INTERNES", context)
        self.assertIn("tls_certificate", context)

    def test_empty_query_returns_no_context(self):
        self.assertEqual(build_expertise_context(""), "")

    def test_semantic_index_can_be_loaded_lazily(self):
        class FakeModel:
            def embed(self, texts):
                return iter([[1.0, 0.0] for _ in texts])

            def query_embed(self, texts):
                return iter([[1.0, 0.0]])

        cases = expertise.load_cases()
        with patch.object(expertise, "_MODEL", FakeModel()), patch.object(
            expertise, "_VECTORS", [[1.0, 0.0] if item["id"] == "idor" else [0.0, 1.0] for item in cases]
        ), patch.object(expertise, "_SEMANTIC_ERROR", None):
            results = search_cases("un utilisateur lit la facture d'un autre compte", limit=1)
        self.assertEqual(results[0]["retrieval"], "hybrid_semantic_multilingual_minilm_plus_lexical")

    def test_unrelated_semantic_matches_are_filtered(self):
        class FakeModel:
            def embed(self, texts):
                return iter([[1.0, 0.0]])

        cases = expertise.load_cases()
        with patch.object(expertise, "_MODEL", FakeModel()), patch.object(
            expertise, "_VECTORS", [[0.0, 1.0] for _ in cases]
        ), patch.object(expertise, "_SEMANTIC_ERROR", None):
            results = search_cases("zzqv unmatched phrase", limit=3)
        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()
