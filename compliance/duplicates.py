"""Conservative duplicate-invoice screening (not a fraud or payment decision).

Exact identifier equality alone is insufficient: invoice IDs are scoped to
vendors, and conflicting totals or dates require human review.
"""
from dataclasses import dataclass, asdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
import re
import unicodedata

DUPLICATE = "likely_duplicate"
DISTINCT = "distinct"
REVIEW = "needs_review"
LABELS = (DUPLICATE, DISTINCT, REVIEW)

@dataclass(frozen=True)
class Invoice:
    invoice_id: str | None
    vendor_gst: str | None
    date: str | None
    total: Decimal | None
    currency: str | None

    def public_fields(self):
        return {**asdict(self), "total": str(self.total) if self.total is not None else None}

def _unique(matches):
    values = set(matches)
    return next(iter(values)) if len(values) == 1 and None not in values else None

def _lines(text, label):
    return re.findall(rf"^[ \t]*(?:{label})[ \t]*[:#=][ \t]*(.*?)[ \t]*$", text,
                      re.IGNORECASE | re.MULTILINE)

def _identifier(value):
    value = unicodedata.normalize("NFKC", value).strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9 ./_-]{0,63}", value) or value in {"N/A", "NA", "NONE", "UNKNOWN"}:
        return None
    return value

def _canonical_id(value):
    # Formatting variations only; leading zeroes remain significant.
    return re.sub(r"[-_ /\.]", "", value)

def _gst(value):
    value = value.strip().upper().replace(" ", "")
    # Syntactic identifier check, not registration or checksum verification.
    return value if re.fullmatch(r"\d{2}[A-Z]{5}\d{4}[A-Z]\dZ[A-Z\d]", value) else None

def _date(value):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return None

def _amount(value):
    value = value.strip().upper()
    match = re.fullmatch(r"(INR|USD|EUR|₹|\$|€)?\s*((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)\s*(INR|USD|EUR)?", value)
    if not match:
        return None
    prefix, number, suffix = match.groups()
    symbols = {"₹": "INR", "$": "USD", "€": "EUR"}
    prefix = symbols.get(prefix, prefix)
    if prefix and suffix and prefix != suffix:
        return None
    try:
        return Decimal(number.replace(",", "")), prefix or suffix
    except InvalidOperation:
        return None

def parse_invoice(text: str) -> Invoice:
    invoice_id = _unique(_identifier(v) for v in _lines(text, r"invoice(?:[ \t]+(?:number|no\.?|id|reference|ref))?|bill(?:[ \t]+(?:number|no\.?|id))"))
    gst = _unique(_gst(v) for v in _lines(text, r"(?:vendor[ \t]+|supplier[ \t]+)?gst(?:in|[ \t]+number|[ \t]+id)?"))
    date = _unique(_date(v) for v in _lines(text, r"(?:invoice[ \t]+|issue[ \t]+)?date"))
    amount = _unique(_amount(v) for v in _lines(text, r"(?:grand[ \t]+|invoice[ \t]+)?total|amount[ \t]+due"))
    amount_value, currency = amount if amount is not None else (None, None)
    currency_lines = _lines(text, r"currency")
    explicit_currency = _unique(v.strip().upper() if v.strip().upper() in {"INR", "USD", "EUR"} else None for v in currency_lines)
    if (currency_lines and explicit_currency is None) or (currency and explicit_currency and currency != explicit_currency):
        amount_value, currency = None, None
    return Invoice(invoice_id, gst, date, amount_value, currency or explicit_currency)

def exact_id_baseline(left: Invoice, right: Invoice) -> str:
    """Naive baseline intentionally ignores vendor and corroborating evidence."""
    return DUPLICATE if left.invoice_id and left.invoice_id == right.invoice_id else DISTINCT

def compare_invoices(left: Invoice, right: Invoice) -> dict:
    """Return a tri-state classification and auditable, non-sensitive reason codes."""
    def result(label, reason):
        return {"label": label, "reason": reason}

    if not left.vendor_gst or not right.vendor_gst:
        return result(REVIEW, "missing_or_ambiguous_vendor")
    if left.vendor_gst != right.vendor_gst:
        return result(DISTINCT, "different_vendor_identifiers")
    if not left.invoice_id or not right.invoice_id:
        return result(REVIEW, "missing_or_ambiguous_invoice_id")
    if any(value is None for value in (left.date, right.date, left.total, right.total, left.currency, right.currency)):
        return result(REVIEW, "missing_or_ambiguous_corroborating_fields")

    same_id = _canonical_id(left.invoice_id) == _canonical_id(right.invoice_id)
    same_amount = left.total == right.total and left.currency == right.currency
    same_date = left.date == right.date
    if same_id:
        if same_amount and same_date:
            return result(DUPLICATE, "vendor_id_date_total_agree")
        return result(REVIEW, "matching_invoice_id_conflicting_date_or_total")
    if same_amount and same_date:
        return result(REVIEW, "different_ids_same_vendor_date_total")
    return result(DISTINCT, "different_invoice_ids_and_corroboration")

def compare_texts(left: str, right: str) -> dict:
    return compare_invoices(parse_invoice(left), parse_invoice(right))
