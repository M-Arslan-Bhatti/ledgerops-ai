from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import AuditEvent, Invoice, InvoiceStatus


def seed_demo_data(db: Session) -> None:
    if (db.scalar(select(func.count()).select_from(Invoice)) or 0) > 0:
        return
    samples = [
        ("INV-2026-1847", "Emirates Office Supplies", "100817300000003", 14280, InvoiceStatus.READY_FOR_APPROVAL),
        ("INV-2026-1846", "Gulf Cloud Services", "100441000000006", 8925, InvoiceStatus.READY_FOR_APPROVAL),
        ("INV-2026-1845", "Al Noor Logistics", "100962500000009", 21440, InvoiceStatus.PROCESSING),
        ("INV-2026-1844", "Vertex Facilities LLC", "100204800000002", 6615, InvoiceStatus.NEEDS_ATTENTION),
        ("INV-2026-1843", "Desert Line Trading", "100735600000005", 11790, InvoiceStatus.READY_FOR_APPROVAL),
    ]
    for index, (number, vendor, trn, total, status) in enumerate(samples):
        subtotal = round(total / 1.05, 2)
        invoice = Invoice(
            invoice_number=number,
            vendor_name=vendor,
            vendor_trn=trn,
            invoice_date=date.today() - timedelta(days=index),
            subtotal=subtotal,
            vat_amount=round(total - subtotal, 2),
            total_amount=total,
            currency="AED",
            confidence_score=0.97 - index * 0.01,
            status=status,
            source_filename=f"{number}.pdf",
        )
        db.add(invoice)
        db.flush()
        db.add(AuditEvent(invoice_id=invoice.id, event_type="demo_seeded", detail="Demo invoice created"))
    db.commit()

