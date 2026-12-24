# Grounded or Not

A small, deterministic checker for English text. It estimates whether a supplied reference supports each claim in an answer. It uses only the Python standard library and runs offline.

## Run

Use Python 3.9 or newer. From this directory, run the three examples with one command.

```sh
python3 checker.py
```

To check your own input, run `python3 checker.py input.json`. Supply a UTF-8 JSON object with two nonempty string fields, `reference` and `answer`, or an array of such objects. See [examples.json](examples.json) for the format. The checker ignores the human annotations `expected` and `reason`. Invalid input produces an error on stderr and a nonzero exit status.

The CLI prints a JSON array with a one-based case number and a list of claims for each input. Each result includes the original claim, verdict, closest reference passage, coverage and a short reason. The closest passage can be weak evidence. If nothing matches, `evidence` is `null`.

For use from Python, import `check` from `checker` and call `check(reference, answer)` to get the list of claim results directly.

## How a verdict is reached

1. **Split both texts** at sentence endings followed by whitespace, line breaks and semicolons. This keeps the gym’s extra training detail attached to its hours so the whole claim can receive partial credit.
2. **Analyze each passage once.** Normalize case and common negative contractions, then extract words and numbers, including decimals. A short filler list removes common grammatical words. Keep qualifiers such as “up to” and “within”. Handle negation separately. Use sets so repetition cannot increase the score.
3. **Select evidence.** Choose the reference passage sharing the most distinct terms with the claim. On a tie, prefer a passage without a detected conflict, then the earliest passage. A single passage makes each verdict easy to inspect and avoids combining unrelated facts.
4. **Calculate coverage** as the count of matched claim terms divided by the count of distinct claim terms. Extra detail in the reference carries no penalty. This lets a shorter answer be fully supported.
5. **Check for conflicts.** Compare the presence of negation in each passage. Associate each numeric token with its next word, or the end of the passage. Where the label is shared, flag any claim value absent from the reference values for that label. This catches swapped book and day counts even if all terms match.

Apply these rules in order.

| Condition | Verdict | Rationale |
| --- | --- | --- |
| No usable terms or coverage below 50% | unsupported | A few shared words may indicate only the topic. |
| Possible numeric or negation conflict | unsupported | A critical detail can change the meaning despite high overlap. |
| Coverage from 50% to less than 100% | partially supported | A substantial portion matches, with some terms missing. |
| Coverage of 100% | supported | Every term matches and both conflict checks passed. |

The 50% cutoff is a simple, uncalibrated choice. Raising it rejects more weak matches and misses more partial ones. Requiring 100% for full support keeps even a short added detail visible. Coverage measures word overlap. It is neither a probability nor proof of truth.

## Tests

```sh
python3 -m unittest -v
```

| Supplied case | Coverage | Expected verdict | Why |
| --- | --- | --- | --- |
| Library | 9/9 | supported | Both the book limit and the loan period match. |
| Store | 1/6 | unsupported | Only “store” matches. The passage concerns returns and says nothing about a warranty. |
| Gym | 9/12 | partially supported | The hours and weekdays match. “Free”, “personal” and “training” are absent. |

The tests also reuse and transform the supplied text to exercise multiple claims, evidence selection, swapped numbers, negation, zero overlap, input validation and the CLI.

## Limitations

- Sentence boundaries can split abbreviations or leave multiple assertions together. The checker can miss support spread across passages.
- Exact words miss synonyms and paraphrases. Sets lose word order and who did what to whom. Short claims can score highly by coincidence.
- Negation is passage-wide. Number labels depend on adjacent words. The checker can miss comparisons, written-out numbers and unit conversions.
- Low overlap is only a hint that a claim is off topic. Unsupported claims may be true outside the reference.
- The checker evaluates stated claims only. Checking for omitted facts would require specifying which facts are mandatory.
- Each claim scans every reference passage. This is reasonable for small documents. A larger evaluation would need more independently labeled cases to measure error rates and tune thresholds.
