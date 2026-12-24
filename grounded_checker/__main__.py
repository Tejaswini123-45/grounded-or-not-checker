"""Run with python -m grounded_checker."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from .checker import check, check_required
from .examples import EXAMPLES, REFERENCE


def main() -> None:
    parser = argparse.ArgumentParser(description="Check answer claims against a policy.")
    reference = parser.add_mutually_exclusive_group()
    reference.add_argument("--reference", help="Reference text")
    reference.add_argument("--reference-file", type=Path, help="UTF-8 reference file")
    answer = parser.add_mutually_exclusive_group()
    answer.add_argument("--answer", help="Answer text")
    answer.add_argument("--answer-file", type=Path, help="UTF-8 answer file")
    parser.add_argument("--required", action="append", default=[],
                        help="Policy-supported fact required in the answer; repeat as needed")
    args = parser.parse_args()
    has_reference = args.reference is not None or args.reference_file is not None
    has_answer = args.answer is not None or args.answer_file is not None
    if has_reference != has_answer:
        parser.error("provide both a reference and an answer, or neither for the demo")
    if args.required and not has_reference:
        parser.error("--required needs a custom reference and answer")
    try:
        if not has_reference:
            cases = [(name, REFERENCE, answer_text) for name, answer_text in EXAMPLES]
        else:
            ref = args.reference_file.read_text(encoding="utf-8") if args.reference_file else args.reference
            ans = args.answer_file.read_text(encoding="utf-8") if args.answer_file else args.answer
            cases = [("Custom", ref, ans)]
        output = [{"case": name, "claims": [asdict(item) for item in check(ref, ans)]}
                  for name, ref, ans in cases]
        if args.required:
            output[0]["required_facts"] = [asdict(item) for item in check_required(ref, ans, args.required)]
        print(json.dumps(output if not has_reference else output[0], indent=2, ensure_ascii=False))
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
