# FinGuard AI

**Explainable financial-document screening and reproducible evaluation**

FinGuard combines Python rule-based checks, a SQLite audit history, a Streamlit review workflow, and optional local Ollama explanations. The duplicate-invoice module has a conservative three-way decision, a synthetic evaluation suite, and a local REST API.

> **Portfolio prototype, not payment authorization or legal/GST compliance advice.** No production dataset or deployment is claimed.

![Validation](https://github.com/annantsharmaa/FinGuard-AI/actions/workflows/tests.yml/badge.svg)

## Highlights

- **Document audit:** PDF, DOCX and TXT text extraction, classification, six heuristic checks, weighted risk scoring, audit history and Markdown reports.
- **Duplicate screening:** compare two invoices by vendor GST-shaped identifier, invoice reference, date, currency and total. Conflicting or missing evidence goes to human review.
- **Evaluation engineering:** 46 explicitly labeled synthetic pairs (18 development, 28 holdout), with multiple document templates, collisions, missing fields, invalid values and contradictory labels. Regenerate data and metrics using the CLI.
- **Local API:** FastAPI health and pairwise-screening endpoints, input validation and reason codes. The API has no authentication or persistence.
- **Quality gates:** regression tests for rules, parser, offline SQLite pipeline, API and reproducibility, plus a GitHub Actions matrix.
- **Optional model evaluation:** run local Ollama against synthetic cases to compare rule-only, model-only and experimental hybrid triage. Model outputs do not drive the production duplicate-screening decision.

## Reproducible benchmark: v1

The held-out synthetic split uses different field labels/order and ten additional uncertainty scenarios. It is a curated regression suite authored alongside the implementation, **not** an independently collected dataset.

### Held-out results (28 pairs)

| Method | Accuracy | Duplicate precision | Duplicate recall | Duplicate F1 | False matches | Unsafe clears | Review rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Exact invoice ID baseline | 32.1% | 22.2% | 80.0% | 34.8% | 14 | 5 | 0% |
| Conservative rules | 100% | 100% | 100% | 100% | 0 | 0 | 60.7% |

The rule set eliminates false matches on these fixtures by checking vendor identity and corroborating evidence, at the cost of routing 17 of 28 cases for manual review. Perfect synthetic performance **does not** establish real-world accuracy. An independent, representative corpus with OCR errors and vendor-specific formats is the next validation milestone.

- [Dataset and labels](evaluation/invoice_pairs_v1.json)
- [Complete confusion matrices and case-level errors](evaluation/results_v1.json)
- [Methodology, failure analysis and limitations](evaluation/README.md)

Reproduce everything offline:

```bash
python -m evaluation.generate_dataset
python -m evaluation.benchmark --output evaluation/results_v1.json
python -m unittest discover -s tests -v
```

Add `--latency` for local measurements. Timings are machine-dependent, so they're excluded from the checked-in result.

## How it works

```mermaid
flowchart LR
  A[PDF / DOCX / TXT] --> B[Text extraction]
  B --> C[Heuristic checks]
  C --> D[Weighted rule score]
  D --> E[Review queue and report]
  C --> F[(SQLite audit trail)]
  D --> F
  G[Two invoice texts] --> H[Structured fields]
  H --> I[Conservative comparison]
  I --> J[Likely duplicate / distinct / needs review]
  K[Synthetic labeled pairs] --> L[Evaluation harness]
  L --> M[Confusion matrix and metrics]
```

### Duplicate-screening decision

| Evidence | Result |
|---|---|
| Vendor identifiers differ | Distinct |
| Vendor, normalized reference, date, amount and currency agree | Likely duplicate |
| Vendor or key fields missing / conflicting | Needs review |
| Same reference, different date, amount or currency | Needs review |
| Different references but same vendor, date and amount | Needs review |

GST identifiers are **format-checked only**, not verified against a government registry. “Distinct” means the pair does not match the implemented heuristic; it never authorizes payment. The module does not infer intent or identify fraud.

## Run the application

```bash
git clone https://github.com/annantsharmaa/FinGuard-AI.git
cd FinGuard-AI
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-api.txt  # optional API and API tests
streamlit run app.py
```

The UI has **Upload & Analyze**, **Duplicate Screening**, **Evaluation Dashboard**, **Review Queue**, **Audit Log**, and **All Documents**.

For a CPU-only/offline audit of a bundled sample:

```bash
python -m agents.pipeline data/sample_docs/invoice_clean.txt --no-llm
```

For a local API (no model required):

```bash
pip install -r requirements-api.txt
uvicorn api:app --host 127.0.0.1 --port 8000
# Open http://127.0.0.1:8000/docs for interactive API tests.
```

```bash
curl http://127.0.0.1:8000/health
```

`POST /v1/duplicates/compare` accepts JSON `{"left_text":"...","right_text":"..."}` and returns a label and reason code. No raw text is echoed or persisted. Run only locally; authentication, TLS, rate limiting and deployment hardening are not provided.

Optional container build (API only):

```bash
docker build -f Dockerfile.api -t finguard-api .
docker run --rm -p 127.0.0.1:8000:8000 finguard-api
```

### Local LLM experiments

Install [Ollama](https://ollama.com/), then `ollama pull llama3`. Start the server with `ollama serve` if needed. The standard audit UI has an optional LLM setting; the rule score is independent of model output. An optional policy flag may escalate a document to manual review, never clear it.

To evaluate the model on synthetic pairs:

```bash
pip install requests
python -m evaluation.benchmark --ollama --latency --output /tmp/finguard-model-results.json
```

This is an explicit experiment; model-only and hybrid modes are research comparisons, not operational decisions. No real LLM scores are included in the committed baseline because Ollama/model execution has not been verified in this environment.

## Development

```text
agents/                 Offline pipeline and optional CrewAI wrapper
compliance/             Heuristic checks and duplicate screening
parsing/                PDF, DOCX and TXT text extraction
risk/                   Deterministic score and review threshold
db/                     SQLite audit records
evaluation/             Synthetic dataset, generator, metrics and results
api.py                  Local FastAPI endpoint
app.py                  Streamlit UI
tests/                  Regression and integration tests
```

Run `python -m unittest discover -s tests -v` to include all available tests. The CI workflow installs API and Streamlit test dependencies; the tests cover the actual synthetic TXT upload and benchmark dashboard. Streamlit dependencies are separate from the API. The original audit rule set is a prototype: missing or unsupported fields may be skipped by legacy checks, and model-generated narratives are not authoritative.

## Next engineering milestones

- Independent synthetic and consented/de-identified validation dataset with OCR and local vendor layout variation.
- Compare retrieval and model-extraction approaches using fixed held-out splits, measure latency and label-review workload.
- Add authentication, production storage, retention controls and an approved deployment before handling real documents.

## Author

**Annant Sharma** · B.Tech CSE (2028)
[GitHub](https://github.com/annantsharmaa) · [LinkedIn](https://www.linkedin.com/in/annantsharmaa/)
