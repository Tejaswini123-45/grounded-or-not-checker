# Grounded or not

A small, offline checker for support answers against a policy. It returns a verdict and, when available, the reference clause that supports or contradicts each claim.

## Run

Requires Python 3.10 or newer. No dependencies or API keys are needed. From the repository root, run the three fictional examples with one command:

```sh
python -m grounded_checker
```

Check your own text:

```sh
python -m grounded_checker --reference "Shipping fees are not refundable." --answer "Shipping fees are refundable."
```

Or use UTF-8 files with `--reference-file policy.txt --answer-file answer.txt`. Output is JSON. The demo returns a list of cases; a custom check returns one case.

To check for omissions, supply each required policy fact with `--required`. Repeat the flag for multiple facts. Each must be a single claim supported by the reference.

```sh
python -m grounded_checker --reference "Returns are accepted within 30 days. Shipping fees are not refundable." --answer "Returns are accepted within 30 days." --required "Shipping fees are not refundable."
```

The result includes `required_facts` with `present`, `missing` or `contradicted` status. Required facts are supplied by the caller because the policy alone does not tell us what every answer must mention.

The Python API is also available:

```python
from grounded_checker import check

results = check("Refunds are available.", "Refunds are available.")
print(results[0].verdict)  # supported
```

## Verdicts and approach

The checker splits text at sentence boundaries, semicolons and newlines. It also splits a limited set of coordinated clauses. It compares normalized tokens while retaining numbers, currency symbols and conditions. A small set of explicit policy phrase rules handles examples such as “shipping charges” and “shipping fees.” Word order and subject identity remain significant.

| Verdict | Meaning |
| --- | --- |
| `supported` | A reference clause matches after normalization. |
| `contradicted` | A matching clause differs by a recognized auxiliary followed by `not`. |
| `unsupported` | No matching clause was found, or matching reference clauses conflict. |

The `evidence` field contains the matching reference wording for supported and contradicted claims. It is `null` for unsupported claims. The `reason` field identifies normalized text, policy phrase rules, a conflict or a missing match. The three examples cover fully supported, unsupported and mixed answers. The API accepts `paraphrases=False` to disable phrase rules.

## Tests

```sh
python -m unittest discover -v
```

Tests cover the examples, explicit negation, changed numbers and currencies, conditions, conflicting reference clauses, paraphrases, required facts, empty input and the CLI.

## Evaluation

```sh
python -m grounded_checker.evaluation
```

This compares normalized text with policy phrase rules on 25 hand-labeled development cases. It prints a confusion matrix, false-support count and individual misses. On this set, accuracy is 60% for normalized text and 88% for phrase rules, with zero false supports for either. These cases were used during development and are not an independent estimate of production accuracy.

## Limitations

This is a conservative lexical baseline for short, plainly written policies. It does not understand general paraphrases, implied facts, pronouns or multi-sentence reasoning. For example, it misses “Unopened items can be returned by customers” against “Customers can return unopened items.” Phrase rules can also be wrong in unusual contexts. Clause splitting is heuristic and can miss or misidentify claims. A matching sentence may depend on context elsewhere in a policy, such as a section heading or exception. `unsupported` means the checker found no reliable match, and does not prove the claim is false. Review verdicts before using them for customer decisions.

With more time, I would build a labeled set of real-world-style paraphrases and exceptions, then evaluate a semantic matcher against this baseline, paying particular attention to false support.

## Development notes

The coding agent was used to implement the checker, examples and tests, and to run the checks. The implementation deliberately uses a small set of inspectable rules so its decisions can be traced to reference text. All example policies are fictional.
