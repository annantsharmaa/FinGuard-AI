# Invoice-pair benchmark v1

## Objective

Measure screening behavior under duplicate, distinct and ambiguous invoice-pair scenarios. Avoid equating duplicate detection with fraud detection or payment authorization.

## Dataset and labels

46 **fictional** invoice pairs (92 rendered texts, not 92 unique documents). All source values and GST-shaped identifiers are synthetic and not verified registrations. Labels are explicit scenario annotations in the generator. Development uses 18 cases rendered in two layouts; holdout uses 28 cases in two different layouts including 10 additional uncertainty/collision cases. Both splits share some scenario patterns, so this is a controlled regression benchmark, not statistically independent real-world validation.

Class labels:

- `likely_duplicate`: vendor, canonical reference, date, amount and currency agree.
- `distinct`: sufficient evidence to distinguish the pair.
- `needs_review`: missing/contradictory evidence or suspicious similarity.

## Comparators

1. Exact-ID baseline: compares normalized-case raw invoice references, ignores vendor and corroboration.
2. Conservative deterministic parser and rules: requires evidence agreement, returns reason code, or abstains for review.
3. Optional LLM-only and experimental hybrid: the CLI calls local Ollama when explicitly requested. Hybrid retains a deterministic duplicate/distinct decision but uses a model label when the rules abstain; this is only an offline experimental comparator. In the app and API, abstentions always go to human review. Unrecognized model output becomes review. Model output can be incorrect; no actual LLM results are claimed.

## Metrics

Confusion matrix (rows expected, columns predicted), three-class accuracy, duplicate one-vs-rest precision, recall and F1, false duplicate matches, unsafe clears (expected duplicate/review but predicted distinct), and review rate. Undefined ratios are null. Latency is optional and omitted from committed results to keep them byte-reproducible.

## Verified observations

On 28 holdout cases, exact ID produced 14 false duplicate matches and five unsafe clears; conservative rules produced neither. The rules abstained on 17 cases (60.7%), revealing a real tradeoff: more review work in exchange for conservative decisions. This result does not establish that the approach generalizes to real financial documents. No deployment, external users, or actual model inference were measured.

## Reproduce

```bash
python -m evaluation.generate_dataset
python -m evaluation.benchmark --output evaluation/results_v1.json
python -m unittest discover -s tests -v
```

Inspect `results_v1.json` for per-split matrices and case-level errors. Future work should use independent reviewers, distribution shift (OCR, nonstandard fields/currencies), a larger independently curated dataset, and measured model cost/latency.
