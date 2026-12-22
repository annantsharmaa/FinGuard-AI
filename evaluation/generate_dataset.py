"""Generate versioned, fictional pairs; labels come from explicit scenarios.

No real vendor, bank, tax-registration, or customer records are used.
The GST-shaped identifiers are synthetic examples, not validated registrations.
"""
import json
from pathlib import Path

DATASET_PATH = Path(__file__).parent / "invoice_pairs_v1.json"

BASE = {"id": "INV-0241", "gst": "07ZZZZZ0001Z1Z0", "date": "2026-06-01", "total": "INR 1,180.00"}
SCENARIOS = [
    ("copy", {}, "likely_duplicate"),
    ("formatting", {"id": "INV 0241", "date": "01/06/2026", "total": "₹1180.00"}, "likely_duplicate"),
    ("case", {"id": "inv-0241", "gst": "07zzzzz0001z1z0"}, "likely_duplicate"),
    ("currency_suffix", {"total": "1180 INR"}, "likely_duplicate"),
    ("other_vendor_reused_id", {"gst": "09ZZZZZ0002Z1Z0"}, "distinct"),
    ("other_vendor_other_id", {"gst": "09ZZZZZ0002Z1Z0", "id": "INV-0242"}, "distinct"),
    ("different_order", {"id": "INV-0242", "total": "INR 2360"}, "distinct"),
    ("different_date", {"id": "INV-0242", "date": "2026-06-02"}, "distinct"),
    ("missing_gst", {"gst": None}, "needs_review"),
    ("missing_id", {"id": None}, "needs_review"),
    ("changed_amount", {"total": "INR 1200"}, "needs_review"),
    ("changed_date", {"date": "2026-06-02"}, "needs_review"),
    ("changed_currency", {"total": "USD 1180"}, "needs_review"),
    ("different_ids_same_amount_date", {"id": "INV-0242"}, "needs_review"),
    ("missing_currency", {"total": "1180"}, "needs_review"),
    ("missing_total", {"total": None}, "needs_review"),
    ("conflicting_totals", {"total": "INR 1180\nGrand Total: INR 1250"}, "needs_review"),
    ("unknown_date", {"date": "June sometime"}, "needs_review"),
]

# Development and holdout differ in labels and ordering, not just vendor name.
TEMPLATES = {
    "dev_a": [("id", "Invoice Number"), ("gst", "GST Number"), ("date", "Date"), ("total", "Total")],
    "dev_b": [("gst", "GSTIN"), ("date", "Invoice Date"), ("id", "Invoice ID"), ("total", "Amount Due")],
    "test_c": [("total", "Grand Total"), ("id", "Bill No."), ("date", "Issue Date"), ("gst", "Supplier GSTIN")],
    "test_d": [("date", "Invoice Date"), ("gst", "Vendor GST"), ("total", "Invoice Total"), ("id", "Invoice Reference")],
}

def render(fields, template):
    return "SYNTHETIC INVOICE — NOT FOR PAYMENT\n" + "\n".join(
        f"{label}: {fields[key]}" for key, label in TEMPLATES[template] if fields.get(key) is not None
    ) + "\n"

def generate():
    pairs = []
    for split, a, b in (("development", "dev_a", "dev_b"), ("holdout", "test_c", "test_d")):
        for index, (scenario, changes, label) in enumerate(SCENARIOS, 1):
            # Vary identifier, amount, vendor and date across splits/cases without
            # making scenario labels a function of the detector implementation.
            left = dict(BASE)
            right = {**BASE, **changes}
            if split == "holdout":
                for fields in (left, right):
                    for field in ("id", "gst", "date", "total"):
                        if isinstance(fields.get(field), str):
                            fields[field] = (fields[field].replace("0241", "0841").replace("0242", "0842")
                                .replace("0001", "0011").replace("0002", "0012")
                                .replace("2026-06", "2026-09").replace("/06/2026", "/09/2026"))
            pairs.append({"case_id": f"{split}-{index:02}", "split": split, "scenario": scenario,
                          "expected": label, "left_template": a, "right_template": b,
                          "left_text": render(left, a), "right_text": render(right, b)})
    # Additional holdout scenarios exercise uncertainty and collision cases
    # distinct from the development suite. These are still synthetic fixtures.
    extra = [
        ("leading_zero_id", {"id": "INV-00241"}, "needs_review"),
        ("mixed_valid_invalid_gst", {"gst": BASE["gst"]+"\nGSTIN: INVALID"}, "needs_review"),
        ("conflicting_vendor_ids", {"gst": BASE["gst"]+"\nGSTIN: 09ZZZZZ0002Z1Z0"}, "needs_review"),
        ("ambiguous_id", {"id": BASE["id"]+"\nInvoice ID: INV-0242"}, "needs_review"),
        ("explicit_currency_agrees", {"total": "1180\nCurrency: INR"}, "likely_duplicate"),
        ("explicit_currency_conflicts", {"total": "INR 1180\nCurrency: USD"}, "needs_review"),
        ("bad_total_format", {"total": "INR 1,18,0"}, "needs_review"),
        ("invalid_calendar_date", {"date": "2026-02-30"}, "needs_review"),
        ("same_vendor_new_order", {"id": "INV-9999", "date": "2026-06-07", "total": "INR 2000"}, "distinct"),
        ("different_vendor_same_value", {"gst": "11ZZZZZ0013Z1Z0", "id": "INV-0098"}, "distinct"),
    ]
    for index, (scenario, changes, label) in enumerate(extra, 19):
        pairs.append({"case_id": f"holdout-{index:02}", "split": "holdout", "scenario": scenario,
            "expected": label, "left_template": "test_c", "right_template": "test_d",
            "left_text": render(BASE, "test_c"), "right_text": render({**BASE, **changes}, "test_d")})
    return {"version": 1, "synthetic": True, "pairs": pairs}

if __name__ == "__main__":
    DATASET_PATH.write_text(json.dumps(generate(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(generate()['pairs'])} synthetic invoice pairs.")
