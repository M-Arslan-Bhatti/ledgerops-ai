from dataclasses import dataclass

import httpx

from ..config import Settings
from ..models import Invoice


@dataclass(frozen=True)
class OdooResult:
    bill_id: str
    mocked: bool


class OdooClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    def create_vendor_bill(self, invoice: Invoice) -> OdooResult:
        if self.settings.odoo_mock or not self.settings.odoo_url:
            return OdooResult(bill_id=f"MOCK-BILL-{invoice.invoice_number}", mocked=True)

        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "object",
                "method": "execute_kw",
                "args": [
                    self.settings.odoo_database,
                    0,
                    self.settings.odoo_api_key,
                    "account.move",
                    "create",
                    [{
                        "move_type": "in_invoice",
                        "invoice_date": invoice.invoice_date.isoformat(),
                        "ref": invoice.invoice_number,
                    }],
                ],
            },
            "id": invoice.id,
        }
        response = httpx.post(f"{self.settings.odoo_url.rstrip('/')}/jsonrpc", json=payload, timeout=20)
        response.raise_for_status()
        result = response.json()
        if result.get("error"):
            raise RuntimeError(result["error"].get("data", {}).get("message", "Odoo rejected the invoice"))
        return OdooResult(bill_id=str(result["result"]), mocked=False)

