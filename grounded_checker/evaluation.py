"""A small hand-labeled development set. Run with python -m grounded_checker.evaluation."""

from collections import Counter
from dataclasses import dataclass
import json

from .checker import check


@dataclass(frozen=True)
class Case:
    reference: str
    answer: str
    expected: str


# Each answer is one claim. Labels describe the policy meaning, not the rules.
CASES = (
    Case("Shipping fees are not refundable.", "Shipping charges are non-refundable.", "supported"),
    Case("Refunds are issued to the original payment method.", "Refunds are sent to the original form of payment.", "supported"),
    Case("Customers can return unopened items within 30 days.", "Customers may return unopened items within 30 days.", "supported"),
    Case("Customers are required to provide a receipt.", "Customers must provide a receipt.", "supported"),
    Case("Shipping is free of charge.", "Shipping is at no charge.", "supported"),
    Case("Refunds go back to the original payment method.", "Refunds are issued to the original payment method.", "supported"),
    Case("Returns are accepted within 14 days.", "Returns are accepted within 14 days.", "supported"),
    Case("Gift cards cannot be refunded.", "Gift cards can not be refunded.", "supported"),
    Case("Customers can return unopened items.", "Unopened items can be returned by customers.", "supported"),
    Case("The warranty lasts two years.", "The warranty lasts 24 months.", "supported"),
    Case("Shipping fees are not refundable.", "Shipping fees are refundable.", "contradicted"),
    Case("Refunds are issued to the original payment method.", "Refunds are not issued to the original payment method.", "contradicted"),
    Case("Gift cards cannot be refunded.", "Gift cards can be refunded.", "contradicted"),
    Case("Shipping charges are refundable.", "Shipping fees are not refundable.", "contradicted"),
    Case("Customers must provide a receipt.", "Customers do not have to provide a receipt.", "contradicted"),
    Case("Returns are accepted within 14 days.", "Returns are not accepted within 14 days.", "contradicted"),
    Case("Returns are accepted within 14 days.", "Returns are accepted within 30 days.", "unsupported"),
    Case("Refunds are issued to the original payment method.", "Refunds are issued to store credit.", "unsupported"),
    Case("Customers can return unopened items.", "Customers can return opened items.", "unsupported"),
    Case("Shipping fees are not refundable.", "Customers receive free return shipping.", "unsupported"),
    Case("Refunds are available if items are unopened.", "Refunds are available.", "unsupported"),
    Case("Customers may request a refund.", "Customers must request a refund.", "unsupported"),
    Case("The seller pays shipping fees.", "The buyer pays shipping fees.", "unsupported"),
    Case("Refunds are $10.", "Refunds are £10.", "unsupported"),
    Case("The store closes at 6 pm.", "The store offers free delivery.", "unsupported"),
)

LABELS = ("supported", "contradicted", "unsupported")


def evaluate(*, paraphrases: bool) -> dict:
    matrix = {label: Counter({other: 0 for other in LABELS}) for label in LABELS}
    misses = []
    for case in CASES:
        results = check(case.reference, case.answer, paraphrases=paraphrases)
        if len(results) != 1:
            raise ValueError(f"Evaluation case must contain one claim: {case.answer}")
        predicted = results[0].verdict
        matrix[case.expected][predicted] += 1
        if predicted != case.expected:
            misses.append({"answer": case.answer, "expected": case.expected, "actual": predicted})
    return {
        "cases": len(CASES),
        "accuracy": round((len(CASES) - len(misses)) / len(CASES), 3),
        "false_supports": sum(matrix[label]["supported"] for label in LABELS if label != "supported"),
        "confusion_matrix": matrix,
        "misses": misses,
    }


if __name__ == "__main__":
    print(json.dumps({"normalized_text": evaluate(paraphrases=False),
                      "policy_rules": evaluate(paraphrases=True)}, indent=2))
