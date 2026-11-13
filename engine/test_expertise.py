import unittest

from expertise import build_expertise_context, expertise_profile, search_cases


class ExpertiseTests(unittest.TestCase):
    def test_case_corpus_is_loaded(self):
        profile = expertise_profile()
        self.assertGreaterEqual(profile["case_count"], 20)

    def test_search_finds_relevant_technical_case(self):
        results = search_cases("facture IDOR accès utilisateur contrôle accès objet", limit=3)
        self.assertTrue(results)
        self.assertEqual(results[0]["id"], "idor")

    def test_context_contains_retrieved_examples(self):
        context = build_expertise_context("certificat TLS expiré renouvellement", limit=2)
        self.assertIn("EXEMPLES TECHNIQUES INTERNES", context)
        self.assertIn("tls_certificate", context)

    def test_empty_query_returns_no_context(self):
        self.assertEqual(build_expertise_context(""), "")


if __name__ == "__main__":
    unittest.main()
