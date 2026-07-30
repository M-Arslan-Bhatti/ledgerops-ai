from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from .models import InvoiceStatus


class InvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    invoice_number: str
    vendor_name: str
    vendor_trn: str | None
    invoice_date: date
    subtotal: float
    vat_amount: float
    total_amount: float
    currency: str
    confidence_score: float
    status: InvoiceStatus
    source_filename: str
    odoo_bill_id: str | None
    retry_count: int
    failure_reason: str | None
    created_at: datetime


class InvoiceList(BaseModel):
    items: list[InvoiceRead]
    total: int


class ApprovalRequest(BaseModel):
    approver: str = Field(default="finance.manager@ledgerops.ai", max_length=255)
    note: str | None = Field(default=None, max_length=1000)


class DashboardMetrics(BaseModel):
    invoices_this_month: int
    processed_today: int
    awaiting_approval_count: int
    awaiting_approval_amount: float
    auto_processed_percent: float
    posted_to_odoo_count: int
    posted_to_odoo_amount: float
    processing_success_percent: float


class MonthlySpend(BaseModel):
    month: str
    amount: float


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    invoice_id: str
    event_type: str
    actor: str
    detail: str
    created_at: datetime

