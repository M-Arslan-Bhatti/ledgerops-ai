def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_dashboard_has_seed_data(client):
    response = client.get("/api/v1/dashboard")
    assert response.status_code == 200
    assert response.json()["invoices_this_month"] >= 5


def test_upload_and_approve_invoice(client):
    upload = client.post(
        "/api/v1/invoices/upload",
        files={"file": ("new-invoice.pdf", b"unique invoice content", "application/pdf")},
    )
    assert upload.status_code == 201
    invoice = upload.json()
    assert invoice["status"] == "ready_for_approval"

    approval = client.post(
        f"/api/v1/invoices/{invoice['id']}/approve",
        json={"approver": "manager@example.com"},
    )
    assert approval.status_code == 200
    assert approval.json()["status"] == "posted_to_odoo"
    assert approval.json()["odoo_bill_id"].startswith("MOCK-BILL-")


def test_rejects_invalid_file_type(client):
    response = client.post(
        "/api/v1/invoices/upload",
        files={"file": ("invoice.txt", b"not an invoice", "text/plain")},
    )
    assert response.status_code == 415

