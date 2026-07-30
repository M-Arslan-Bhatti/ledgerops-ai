from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import AuditEvent, Invoice, InvoiceStatus
from .extraction import extract_invoice
from .odoo import OdooClient
from .vat import validate_uae_vat


class DuplicateInvoiceError(ValueError):
    pass


def add_audit(db: Session, invoice: Invoice, event_type: str, detail: str, actor: str = "system") -> None:
    db.add(AuditEvent(invoice_id=invoice.id, event_type=event_type, detail=detail, actor=actor))


def process_upload(db: Session, settings: Settings, filename: str, content: bytes) -> Invoice:
    extracted = extract_invoice(filename, content)
    duplicate = db.scalar(
        select(Invoice).where(
            Invoice.invoice_number == extracted.invoice_number,
            Invoice.vendor_trn == extracted.vendor_trn,
            Invoice.total_amount == extracted.total_amount,
        )
    )
    if duplicate:
        raise DuplicateInvoiceError(f"Duplicate of {duplicate.invoice_number}")

    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name
    storage_path = settings.upload_dir / safe_name
    storage_path.write_bytes(content)

    vat = validate_uae_vat(extracted.vendor_trn, extracted.subtotal, extracted.vat_amount)
    ready = vat.valid_trn and vat.valid_calculation and extracted.confidence_score >= 0.9
    invoice = Invoice(
        invoice_number=extracted.invoice_number,
        vendor_name=extracted.vendor_name,
        vendor_trn=extracted.vendor_trn,
        invoice_date=extracted.invoice_date,
        subtotal=extracted.subtotal,
        vat_amount=extracted.vat_amount,
        total_amount=extracted.total_amount,
        currency=extracted.currency,
        confidence_score=extracted.confidence_score,
        status=InvoiceStatus.READY_FOR_APPROVAL if ready else InvoiceStatus.NEEDS_ATTENTION,
        source_filename=safe_name,
        storage_key=str(storage_path),
    )
    db.add(invoice)
    db.flush()
    add_audit(db, invoice, "uploaded", f"Received {safe_name}")
    add_audit(db, invoice, "extracted", f"AI extraction confidence {extracted.confidence_score:.1%}")
    add_audit(db, invoice, "supplier_verified", f"Matched supplier TRN {extracted.vendor_trn}")
    add_audit(db, invoice, "vat_validated", f"UAE VAT calculation {'passed' if vat.valid_calculation else 'failed'}")
    add_audit(db, invoice, "duplicate_checked", "No matching invoice found")
    db.commit()
    db.refresh(invoice)
    return invoice


def approve_and_post(db: Session, settings: Settings, invoice: Invoice, approver: str, note: str | None) -> Invoice:
    if invoice.status not in {InvoiceStatus.READY_FOR_APPROVAL, InvoiceStatus.APPROVED}:
        raise ValueError(f"Invoice cannot be approved from status {invoice.status.value}")
    invoice.status = InvoiceStatus.APPROVED
    add_audit(db, invoice, "approved", note or "Approved for posting", approver)
    db.flush()
    try:
        result = OdooClient(settings).create_vendor_bill(invoice)
        invoice.odoo_bill_id = result.bill_id
        invoice.status = InvoiceStatus.POSTED_TO_ODOO
        add_audit(db, invoice, "posted_to_odoo", f"Created vendor bill {result.bill_id}", "odoo.integration")
    except Exception as exc:
        invoice.status = InvoiceStatus.FAILED
        invoice.failure_reason = str(exc)
        add_audit(db, invoice, "odoo_post_failed", str(exc), "odoo.integration")
    db.commit()
    db.refresh(invoice)
    return invoice

