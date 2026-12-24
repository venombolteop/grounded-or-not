"""The three original cases plus mechanical checks derived from their text."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from checker import check

HERE = Path(__file__).parent
CASES = json.loads((HERE / "examples.json").read_text(encoding="utf-8"))
LIBRARY, STORE, GYM = CASES


class CheckerTests(unittest.TestCase):
    def assert_case(self, case, coverage):
        results = check(case["reference"], case["answer"])
        self.assertEqual(len(results), 1)
        result = results[0]
        self.assertEqual(result["verdict"], case["expected"], result)
        self.assertEqual(result["coverage"], coverage)
        self.assertEqual(result["evidence"], case["reference"])
        return result

    def test_library(self):
        self.assert_case(LIBRARY, "9/9")

    def test_store(self):
        self.assert_case(STORE, "1/6")

    def test_gym(self):
        result = self.assert_case(GYM, "9/12")
        self.assertIn("free, personal, training", result["reason"])

    def test_multiple_claims_select_their_own_evidence(self):
        reference = " ".join(case["reference"] for case in reversed(CASES))
        for separator in (" ", "; ", "\n"):
            with self.subTest(separator=separator):
                answer = separator.join(case["answer"] for case in CASES)
                results = check(reference, answer)
                self.assertEqual([r["claim"] for r in results], [c["answer"] for c in CASES])
                self.assertEqual([r["verdict"] for r in results], [c["expected"] for c in CASES])
                self.assertEqual([r["evidence"] for r in results], [c["reference"] for c in CASES])

    def test_swapped_numbers_override_full_overlap(self):
        swapped = LIBRARY["answer"].replace("5 books for 14 days", "14 books for 5 days")
        result, = check(LIBRARY["reference"], swapped)
        self.assertEqual(result["coverage"], "9/9")
        self.assertEqual(result["verdict"], "unsupported")
        self.assertIn("numeric conflict", result["reason"])

    def test_negation_and_tied_evidence(self):
        negated = LIBRARY["reference"].replace("can", "cannot")
        result, = check(negated, LIBRARY["answer"])
        self.assertEqual(result["verdict"], "unsupported")
        self.assertIn("negation", result["reason"])
        result, = check(negated + " " + LIBRARY["reference"], LIBRARY["answer"])
        self.assertEqual(result["evidence"], LIBRARY["reference"])

    def test_no_overlap(self):
        result, = check(GYM["reference"], STORE["answer"])
        self.assertEqual(result["verdict"], "unsupported")
        self.assertIsNone(result["evidence"])

    def test_invalid_inputs(self):
        for invalid in ("", "   ", None, 42):
            with self.assertRaises(ValueError):
                check(invalid, STORE["answer"])
            with self.assertRaises(ValueError):
                check(STORE["reference"], invalid)

    def test_cli(self):
        output = subprocess.check_output([sys.executable, HERE / "checker.py"], text=True)
        actual = [case["claims"][0]["verdict"] for case in json.loads(output)]
        self.assertEqual(actual, [case["expected"] for case in CASES])


if __name__ == "__main__":
    unittest.main()
