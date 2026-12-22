"""Optional local-only FastAPI interface for duplicate invoice screening.

No authentication or persistence: run on localhost and do not expose to the
public internet. Input is text, and the response contains no copied document text.
"""
from fastapi import FastAPI
from pydantic import BaseModel, Field
from compliance.duplicates import compare_texts

app = FastAPI(title="FinGuard AI — duplicate screening", version="1.0.0")

class InvoicePair(BaseModel):
    left_text: str = Field(min_length=1, max_length=100_000)
    right_text: str = Field(min_length=1, max_length=100_000)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/v1/duplicates/compare")
def compare(pair: InvoicePair):
    return compare_texts(pair.left_text, pair.right_text)
