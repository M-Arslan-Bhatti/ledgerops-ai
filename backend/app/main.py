from contextlib import asynccontextmanager
from datetime import UTC, date, datetime

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import extract, func, or_, select
from sqlalchemy.orm import Session

from .config import get_settings
from .database import Base, SessionLocal, engine, get_db
from .models import AuditEvent, Invoice, InvoiceStatus
from .schemas import ApprovalRequest, AuditEventRead, DashboardMetrics, InvoiceList, InvoiceRead, MonthlySpend
from .seed import seed_demo_data
from .services.workflow import DuplicateInvoiceError, approve_and_post, process_upload

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_demo_data(db)
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="AI invoice processing and Odoo automation API.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.frontend_origin.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "ledgerops-api", "environment": settings.environment}


@app.get(f"{settings.api_prefix}/invoices", response_model=InvoiceList)
def list_invoices(
    q: str | None = Query(default=None, max_length=100),
    status: InvoiceStatus | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> InvoiceList:
    query = select(Invoice)
    count_query = select(func.count()).select_from(Invoice)
    if q:
        predicate = or_(Invoice.vendor_name.ilike(f"%{q}%"), Invoice.invoice_number.ilike(f"%{q}%"))
        query, count_query = query.where(predicate), count_query.where(predicate)
    if status:
        query, count_query = query.where(Invoice.status == status), count_query.where(Invoice.status == status)
    items = db.scalars(query.order_by(Invoice.created_at.desc()).limit(limit)).all()
    return InvoiceList(items=list(items), total=db.scalar(count_query) or 0)


@app.get(f"{settings.api_prefix}/invoices/{{invoice_id}}", response_model=InvoiceRead)
def get_invoice(invoice_id: str, db: Session = Depends(get_db)) -> Invoice:
    invoice = db.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@app.post(f"{settings.api_prefix}/invoices/upload", response_model=InvoiceRead, status_code=201)
async def upload_invoice(file: UploadFile = File(...), db: Session = Depends(get_db)) -> Invoice:
    if file.content_type not in {"application/pdf", "image/png", "image/jpeg"}:
        raise HTTPException(status_code=415, detail="Upload a PDF, PNG, or JPEG invoice")
    content = await file.read((settings.max_upload_mb * 1024 * 1024) + 1)
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB")
    try:
        return process_upload(db, settings, file.filename or "invoice.pdf", content)
    except DuplicateInvoiceError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post(f"{settings.api_prefix}/invoices/{{invoice_id}}/approve", response_model=InvoiceRead)
def approve_invoice(invoice_id: str, payload: ApprovalRequest, db: Session = Depends(get_db)) -> Invoice:
    invoice = db.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    try:
        return approve_and_post(db, settings, invoice, payload.approver, payload.note)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post(f"{settings.api_prefix}/invoices/{{invoice_id}}/retry", response_model=InvoiceRead)
def retry_invoice(invoice_id: str, db: Session = Depends(get_db)) -> Invoice:
    invoice = db.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status != InvoiceStatus.FAILED:
        raise HTTPException(status_code=409, detail="Only failed invoices can be retried")
    invoice.retry_count += 1
    invoice.status = InvoiceStatus.READY_FOR_APPROVAL
    invoice.failure_reason = None
    db.commit()
    return approve_and_post(db, settings, invoice, "retry.worker", "Automatic retry")


@app.get(f"{settings.api_prefix}/invoices/{{invoice_id}}/audit", response_model=list[AuditEventRead])
def invoice_audit(invoice_id: str, db: Session = Depends(get_db)) -> list[AuditEvent]:
    if not db.get(Invoice, invoice_id):
        raise HTTPException(status_code=404, detail="Invoice not found")
    return list(db.scalars(select(AuditEvent).where(AuditEvent.invoice_id == invoice_id).order_by(AuditEvent.created_at.desc())).all())


@app.get(f"{settings.api_prefix}/dashboard", response_model=DashboardMetrics)
def dashboard(db: Session = Depends(get_db)) -> DashboardMetrics:
    now = datetime.now(UTC)
    all_invoices = list(db.scalars(select(Invoice)).all())
    this_month = [i for i in all_invoices if i.created_at.year == now.year and i.created_at.month == now.month]
    pending = [i for i in all_invoices if i.status == InvoiceStatus.READY_FOR_APPROVAL]
    posted = [i for i in all_invoices if i.status == InvoiceStatus.POSTED_TO_ODOO]
    automated = [i for i in all_invoices if i.confidence_score >= 0.9]
    successful = [i for i in all_invoices if i.status != InvoiceStatus.FAILED]
    return DashboardMetrics(
        invoices_this_month=len(this_month),
        processed_today=sum(1 for i in all_invoices if i.created_at.date() == date.today()),
        awaiting_approval_count=len(pending),
        awaiting_approval_amount=round(sum(i.total_amount for i in pending), 2),
        auto_processed_percent=round(len(automated) / max(len(all_invoices), 1) * 100, 1),
        posted_to_odoo_count=len(posted),
        posted_to_odoo_amount=round(sum(i.total_amount for i in posted), 2),
        processing_success_percent=round(len(successful) / max(len(all_invoices), 1) * 100, 1),
    )


@app.get(f"{settings.api_prefix}/analytics/monthly-spend", response_model=list[MonthlySpend])
def monthly_spend(db: Session = Depends(get_db)) -> list[MonthlySpend]:
    rows = db.execute(
        select(
            extract("year", Invoice.invoice_date).label("year"),
            extract("month", Invoice.invoice_date).label("month"),
            func.sum(Invoice.total_amount).label("amount"),
        ).group_by("year", "month").order_by("year", "month")
    ).all()
    return [MonthlySpend(month=f"{int(row.year):04d}-{int(row.month):02d}", amount=round(row.amount or 0, 2)) for row in rows]

