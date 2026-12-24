"""Check answer claims against a reference using deterministic word overlap."""

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

FILLERS = set(
    "a an the is are was were be been being do does did and or but of for on in at with".split()
)
NEGATIONS = {"no", "not", "never", "without"}
PARTIAL_THRESHOLD = 0.5


def split_claims(text):
    """Keep modifiers attached. Split on sentence endings, lines and semicolons."""
    parts = re.split(r"(?<=[.!?])\s+|[;\r\n]+", text)
    return [part.strip() for part in parts if part.strip()]


@dataclass
class Passage:
    text: str
    terms: set[str]
    negated: bool
    quantities: dict[str, set[str]]


def analyze(original):
    text = original.casefold().replace("’", "'").replace("cannot", "can not")
    text = text.replace("can't", "can not").replace("n't", " not")
    tokens = re.findall(r"\d+(?:\.\d+)?|[^\W\d_]+", text)
    terms = set(tokens) - FILLERS - NEGATIONS
    negated = bool(NEGATIONS.intersection(tokens))

    # Bind a number to the word after it so swapping two limits is detectable.
    quantities = {}
    for index, token in enumerate(tokens):
        if token[0].isdigit():
            label = tokens[index + 1] if index + 1 < len(tokens) else ""
            quantities.setdefault(label, set()).add(token)
    return Passage(original, terms, negated, quantities)


def find_conflict(claim, passage):
    if claim.negated != passage.negated:
        return "Possible negation conflict."
    for label, values in claim.quantities.items():
        known = passage.quantities.get(label)
        if known and not values.issubset(known):
            return f"Possible numeric conflict for {label or 'a final number'}."
    return None


def check_claim(claim, passages):
    def rank(passage):
        overlap = len(claim.terms & passage.terms)
        return overlap, find_conflict(claim, passage) is None

    # On equal overlap prefer consistency, then the first passage in document order.
    evidence = max(passages, key=rank)
    conflict = find_conflict(claim, evidence)
    missing = claim.terms - evidence.terms
    total = len(claim.terms)
    overlap = total - len(missing)
    if not total:
        verdict, reason = "unsupported", "No meaningful terms to check."
    elif not overlap:
        verdict, reason = "unsupported", "No matching terms. The claim may be off topic."
    elif overlap / total < PARTIAL_THRESHOLD:
        matched = ", ".join(sorted(claim.terms & evidence.terms))
        verdict = "unsupported"
        reason = f"Only {matched} matched. The claim may be off topic."
    elif conflict:
        verdict, reason = "unsupported", conflict
    elif missing:
        verdict = "partially supported"
        reason = "The selected passage lacks " + ", ".join(sorted(missing)) + "."
    else:
        verdict, reason = "supported", "All claim terms match with no detected conflict."

    return {
        "claim": claim.text,
        "verdict": verdict,
        "evidence": evidence.text if overlap else None,
        "coverage": f"{overlap}/{total}" if total else None,
        "reason": reason,
    }


def check(reference, answer):
    """Return one result per claim. Neither input may be empty."""
    if not isinstance(reference, str) or not isinstance(answer, str):
        raise ValueError("reference and answer must both be strings")
    passages = [analyze(text) for text in split_claims(reference)]
    claims = split_claims(answer)
    if not passages or not claims:
        raise ValueError("reference and answer must both contain text")
    return [check_claim(analyze(claim), passages) for claim in claims]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "file", nargs="?", type=Path, default=Path(__file__).with_name("examples.json"),
        help="JSON input file (defaults to the bundled examples)",
    )
    args = parser.parse_args()
    try:
        data = json.loads(args.file.read_text(encoding="utf-8"))
        cases = data if isinstance(data, list) else [data]
        if not cases or not all(isinstance(case, dict) for case in cases):
            raise ValueError("expected a JSON object or a nonempty array of objects")
        results = [
            {"case": index, "claims": check(case.get("reference"), case.get("answer"))}
            for index, case in enumerate(cases, start=1)
        ]
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
