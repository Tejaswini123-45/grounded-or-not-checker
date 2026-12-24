import json
import subprocess
import sys
import unittest

from grounded_checker import check, check_required
from grounded_checker.evaluation import CASES, evaluate
from grounded_checker.examples import EXAMPLES, REFERENCE


class CheckerTests(unittest.TestCase):
    def test_examples(self):
        expected = [["supported"], ["unsupported"], ["supported", "unsupported"]]
        for (_, answer), verdicts in zip(EXAMPLES, expected):
            with self.subTest(answer=answer):
                results = check(REFERENCE, answer)
                self.assertEqual([r.verdict for r in results], verdicts)
                for result in results:
                    if result.verdict == "supported":
                        self.assertIn(result.evidence, REFERENCE)

    def test_contradiction_and_changed_details(self):
        results = check(REFERENCE, "Shipping fees are refundable. "
                        "Customers can return unopened items within 60 days.")
        self.assertEqual([r.verdict for r in results], ["contradicted", "unsupported"])
        self.assertEqual(results[0].evidence, "Shipping fees are not refundable.")

    def test_clause_split_and_conflict(self):
        results = check("Refunds are available.", "Refunds are available and shipping is free.")
        self.assertEqual([r.verdict for r in results], ["supported", "unsupported"])
        self.assertEqual(check("Refunds are available. Refunds are not available.",
                               "Refunds are available.")[0].verdict, "unsupported")

    def test_empty_and_question(self):
        self.assertEqual(check(REFERENCE, "  "), [])
        self.assertEqual(check("Refunds are available?", "Refunds are available.")[0].verdict,
                         "unsupported")
        self.assertEqual(check("Refunds are available and shipping is free?",
                               "Refunds are available.")[0].verdict, "unsupported")

    def test_negation_inside_condition_is_not_a_direct_contradiction(self):
        result = check("Refunds are available if items are opened.",
                       "Refunds are available if items are not opened.")[0]
        self.assertEqual(result.verdict, "unsupported")

    def test_cli_custom(self):
        output = subprocess.check_output([sys.executable, "-m", "grounded_checker",
                                          "--reference", "Refunds are available.",
                                          "--answer", "Refunds are available."], text=True)
        self.assertEqual(json.loads(output)["claims"][0]["verdict"], "supported")

    def test_preserves_conditions_and_amounts(self):
        self.assertEqual(check("Refunds are $10.", "Refunds are £10.")[0].verdict,
                         "unsupported")
        self.assertEqual(check("Refunds are available if items are unopened.",
                               "Refunds are available.")[0].verdict, "unsupported")
        self.assertEqual(check("Refunds are available if items are unopened and shipping is free.",
                               "Shipping is free.")[0].verdict, "unsupported")

    def test_policy_paraphrases(self):
        result = check("Shipping fees are not refundable.",
                       "Shipping charges are non-refundable.")[0]
        self.assertEqual((result.verdict, result.reason), ("supported", "policy phrase rules"))
        self.assertEqual(check("Shipping fees are not refundable.",
                               "Shipping charges are refundable.")[0].verdict, "contradicted")
        self.assertEqual(check("Customers may return opened items.",
                               "Customers must return opened items.")[0].verdict, "unsupported")
        self.assertEqual(check("The seller pays shipping fees.",
                               "The buyer pays shipping fees.")[0].verdict, "unsupported")
        self.assertEqual(check("Shipping fees are not refundable.",
                               "Shipping charges are non-refundable.", paraphrases=False)[0].verdict,
                         "unsupported")

    def test_required_facts(self):
        reference = "Returns are accepted within 30 days. Shipping fees are not refundable."
        required = ["Returns are accepted within 30 days.", "Shipping fees are not refundable."]
        results = check_required(reference, "Returns are accepted within 30 days.", required)
        self.assertEqual([r.status for r in results], ["present", "missing"])
        self.assertIsNotNone(results[0].evidence)
        results = check_required(reference, "Shipping fees are refundable.", required)
        self.assertEqual(results[1].status, "contradicted")
        with self.assertRaises(ValueError):
            check_required(reference, "", ["Returns are accepted within 90 days."])

    def test_required_cli(self):
        output = subprocess.check_output([
            sys.executable, "-m", "grounded_checker", "--reference", "Refunds are available.",
            "--answer", "Customers receive credit.", "--required", "Refunds are available."
        ], text=True)
        self.assertEqual(json.loads(output)["required_facts"][0]["status"], "missing")

    def test_evaluation(self):
        baseline = evaluate(paraphrases=False)
        rules = evaluate(paraphrases=True)
        self.assertEqual(rules["cases"], len(CASES))
        self.assertGreater(rules["accuracy"], baseline["accuracy"])
        self.assertEqual(rules["false_supports"], 0)
