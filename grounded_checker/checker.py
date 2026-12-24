"""Conservative sentence-level matching for short policy documents."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class ClaimResult:
    claim: str
    verdict: str
    evidence: str | None
    reason: str


@dataclass(frozen=True)
class RequiredFactResult:
    fact: str
    status: str
    evidence: str | None


def _sentences(text: str) -> list[str]:
    # Split independent clauses only when the right side has a clear subject
    # and auxiliary. Keep qualifiers and ordinary lists attached to the claim.
    parts = re.split(r"(?<=[.!?])\s+|[;\n]+", text.strip())
    result = []
    for part in parts:
        # A question is not an assertion, including its coordinated clauses.
        if part.rstrip().endswith("?"):
            result.append(part.strip())
            continue
        # Keep conditions attached to the statement they qualify.
        if re.search(r"\b(if|unless|except|when|provided|only)\b", part, re.IGNORECASE):
            result.append(part.strip())
            continue
        pieces = re.split(
            r",?\s+and\s+(?=(?:(?:the|a|an|your|our)\s+(?:\w+\s+){0,3}\w+|customers|users|refunds|returns|shipping)\s+(?:is|are|can|will|must|may|does|do|receive)\b)",
            part, flags=re.IGNORECASE)
        result.extend(piece.strip() for piece in pieces if piece.strip())
    return result


def _tokens(text: str) -> tuple[str, ...]:
    text = text.lower().replace("’", "'")
    for short, expanded in {"isn't": "is not", "aren't": "are not", "can't": "can not", "cannot": "can not", "doesn't": "does not", "don't": "do not", "won't": "will not"}.items():
        text = re.sub(r"\b" + re.escape(short) + r"\b", expanded, text)
    # Preserve currency symbols and internal punctuation.
    return tuple(re.findall(r"\w+(?:[.']\w+)*|[^\w\s]", text.rstrip(".!?")))


# Narrow, inspectable rewrites. Keep subjects, quantities, conditions and word
# order intact. These are policy-domain conventions, not general synonyms.
_PHRASES = (
    (r"\bshipping charges\b", "shipping fees"),
    (r"\bfor free\b", "free of charge"),
    (r"\bat no charge\b", "free of charge"),
    (r"\b(is|are) non[- ]?refundable\b", r"\1 not refundable"),
    (r"\b(refunds are|refund is) sent to\b", r"\1 issued to"),
    (r"\b(refunds are|refund is) not sent to\b", r"\1 not issued to"),
    (r"\brefunds go back to\b", "refunds are issued to"),
    (r"\boriginal form of payment\b", "original payment method"),
    (r"\b(is|are) required to\b", "must"),
    (r"\bcustomers are allowed to return\b", "customers can return"),
    (r"\bcustomers may return\b", "customers can return"),
)


def _canonical_tokens(text: str) -> tuple[str, ...]:
    normalized = text.lower()
    for pattern, replacement in _PHRASES:
        normalized = re.sub(pattern, replacement, normalized)
    return _tokens(normalized)


def _polarity(tokens: tuple[str, ...]) -> tuple[tuple[str, ...], bool]:
    # Only recognize a single 'not' directly after an auxiliary.
    auxiliaries = {"is", "are", "was", "were", "can", "will", "must", "may", "do", "does", "did"}
    positions = [i for i, token in enumerate(tokens) if token == "not"]
    if (len(positions) == 1 and positions[0] > 0
            and tokens[positions[0] - 1] in auxiliaries
            and not set(tokens[:positions[0]]).intersection({"if", "unless", "when", "provided", "except"})
            and tokens[positions[0] + 1:positions[0] + 2] != ("only",)):
        i = positions[0]
        return tokens[:i] + tokens[i + 1:], True
    return tokens, False


def check(reference: str, answer: str, *, paraphrases: bool = True) -> list[ClaimResult]:
    """Return supported, contradicted, or unsupported for each answer clause.

    Evidence is an original reference clause. Unsupported claims have no evidence.
    Conflicting reference clauses are treated as unsupported to avoid false certainty.
    """
    tokenize = _canonical_tokens if paraphrases else _tokens
    indexed = [(sentence, tokenize(sentence)) for sentence in _sentences(reference)
               if not sentence.endswith("?")]
    results = []
    for claim in _sentences(answer):
        tokens = tokenize(claim)
        matches = []
        if tokens and not claim.endswith("?"):
            base, negative = _polarity(tokens)
            for sentence, other in indexed:
                other_base, other_negative = _polarity(other)
                if base == other_base:
                    verdict = "supported" if negative == other_negative else "contradicted"
                    raw_base, _ = _polarity(_tokens(claim))
                    raw_other, _ = _polarity(_tokens(sentence))
                    method = "normalized text" if raw_base == raw_other else "policy phrase rules"
                    matches.append((verdict, sentence, method))
        verdicts = {verdict for verdict, _, _ in matches}
        if len(verdicts) == 1:
            verdict, evidence, method = matches[0]
            results.append(ClaimResult(claim, verdict, evidence, method))
        else:
            reason = "conflicting reference clauses" if verdicts else "no matching reference clause"
            results.append(ClaimResult(claim, "unsupported", None, reason))
    return results


def check_required(reference: str, answer: str, required_facts: list[str]) -> list[RequiredFactResult]:
    """Check explicitly supplied, policy-supported facts for inclusion in an answer.

    Each required fact must be a single claim supported by the reference.
    Evidence, when present, comes from the answer.
    """
    results = []
    for fact in required_facts:
        policy_match = check(reference, fact)
        if len(policy_match) != 1 or policy_match[0].verdict != "supported":
            raise ValueError(f"Required fact must be one supported claim: {fact!r}")
        answer_match = check(answer, fact)[0]
        status = {"supported": "present", "contradicted": "contradicted",
                  "unsupported": "missing"}[answer_match.verdict]
        results.append(RequiredFactResult(fact, status, answer_match.evidence))
    return results
