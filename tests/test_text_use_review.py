import unittest

from local_llm_benchmark.text_use_review import AXES, VERSION, check_pair_choice, check_text_use


class TextUseReviewTests(unittest.TestCase):
    def setUp(self):
        self.text = "Zwei von zehn Antworten."
        self.review = {
            "schema": VERSION, "reviewer": "codex", "purpose": "Kurzbericht",
            "assessments": {axis: dict(status="clear", why="Nenner erkennbar",
                                      quote="von zehn", reference="Tabelle 1") for axis in AXES},
            "usability": 4, "reason": "Fertig",
        }

    def test_release_requires_all_checks(self):
        self.assertTrue(check_text_use(self.review, self.text)["ready"])
        for axis in AXES:
            finding = self.review["assessments"][axis]
            for value in ("unknown", "substantial", "local"):
                finding.update(status=value, repair="Prüfen")
                with self.assertRaises(ValueError):
                    check_text_use(self.review, self.text)
            finding["status"] = "clear"

    def test_no_inferred_human_judgment(self):
        self.review.update(usability=None)
        result = check_text_use(self.review, self.text)
        self.assertIsNone(result["ready"])
        self.assertIsNone(result["usability"])

    def test_short_but_essential_repair(self):
        self.review["assessments"]["fidelity"].update(
            status="substantial", why="Nenner falsch", repair="Zehn durch hundert ersetzen")
        self.review.update(usability=3, reason="Ein Wort muss korrigiert werden")
        self.assertFalse(check_text_use(self.review, self.text)["ready"])

    def test_quotes_reference_and_ordinal(self):
        with self.assertRaises(ValueError):
            check_text_use(self.review, "Andere Passage")
        for value in (True, 4.1, -1):
            with self.assertRaises(ValueError):
                check_text_use(dict(self.review, usability=value), self.text)
        self.review["assessments"]["fidelity"]["reference"] = ""
        with self.assertRaises(ValueError):
            check_text_use(self.review, self.text)

    def test_better_can_still_be_unusable(self):
        choice = dict(preference="B", basis="neither", stage="first_read", why="Beide zu lang")
        check_pair_choice(choice)
        with self.assertRaises(ValueError):
            check_pair_choice(dict(choice, basis=""))
