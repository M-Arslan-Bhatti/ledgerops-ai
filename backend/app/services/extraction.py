import hashlib
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class ExtractedInvoice:
    invoice_number: str
    vendor_name: str
    vendor_trn: str
    invoice_date: date
    subtotal: float
    vat_amount: float
    total_amount: float
    currency: str
    confidence_score: float


VENDORS = (
    ("Emirates Office Supplies", "100817300000003"),
    ("Gulf Cloud Services", "100441000000006"),
    ("Al Noor Logistics", "100962500000009"),
    ("Vertex Facilities LLC", "100204800000002"),
)


def extract_invoice(filename: str, content: bytes) -> ExtractedInvoice:
    """Deterministic demo extractor; production adapters can call Textract or Azure DI."""
    digest = hashlib.sha256(content or filename.encode()).hexdigest()
    seed = int(digest[:8], 16)
    vendor_name, trn = VENDORS[seed % len(VENDORS)]
    subtotal = round(1500 + (seed % 50000) / 10, 2)
    vat = round(subtotal * 0.05, 2)
    return ExtractedInvoice(
        invoice_number=f"INV-{date.today().year}-{1000 + seed % 8000}",
        vendor_name=vendor_name,
        vendor_trn=trn,
        invoice_date=date.today(),
        subtotal=subtotal,
        vat_amount=vat,
        total_amount=round(subtotal + vat, 2),
        currency="AED",
        confidence_score=round(0.91 + (seed % 80) / 1000, 3),
    )

