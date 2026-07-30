# LedgerOps AI architecture

## Public portfolio deployment

```mermaid
flowchart LR
    U[Finance user] --> W[Vercel CDN]
    W --> UI[Next.js / React dashboard]
    UI -->|HTTPS + CORS allowlist| API[FastAPI serverless API]
    API --> DB[(Neon PostgreSQL)]
    API --> OCR[Deterministic OCR demo adapter]
    API --> VAT[UAE VAT and TRN rules]
    API --> DUP[Duplicate fingerprint check]
    API --> ODOO[Mock Odoo JSON-RPC adapter]
    API --> AUDIT[(Audit events)]

    subgraph Vercel
        W
        UI
        API
    end

    subgraph Durable data
        DB
        AUDIT
    end
```

The public demo keeps relational workflow and audit data in Neon. Uploaded
documents use temporary serverless storage and the Odoo adapter intentionally
runs in mock mode.

## AWS production target

```mermaid
flowchart TB
    USER[Finance team] --> CDN[CloudFront + WAF]
    CDN --> WEB[React application]
    WEB --> ALB[Application Load Balancer]
    ALB --> API[ECS Fargate / FastAPI]

    API --> RDS[(PostgreSQL)]
    API --> S3[(Encrypted S3 invoice bucket)]
    API --> AI[Textract / Azure DI / OpenAI]
    API --> ODOO[Odoo JSON-RPC]
    API --> QUEUE[SQS retry queue]
    API --> N8N[n8n workflows]
    N8N --> MSG[Email / Teams / Slack]

    QUEUE --> WORKER[ECS worker]
    WORKER --> ODOO
    API --> LOGS[CloudWatch + Sentry]

    GHA[GitHub Actions via OIDC] --> ECR[ECR]
    ECR --> API
    TF[Terraform] --> CDN
    TF --> ALB
    TF --> API
    TF --> RDS
    TF --> S3
```

The repository includes Terraform for the ECS, ECR, ALB, S3 and CloudWatch
layers. The database, queue and edge-security components above describe the
recommended production expansion.

## Invoice processing sequence

```mermaid
sequenceDiagram
    actor Manager
    participant UI as React dashboard
    participant API as FastAPI
    participant AI as OCR adapter
    participant DB as PostgreSQL
    participant ERP as Odoo adapter

    Manager->>UI: Upload invoice
    UI->>API: Multipart PDF/image
    API->>AI: Extract normalized fields
    AI-->>API: Vendor, TRN, date, VAT, totals
    API->>DB: Validate and duplicate check
    DB-->>API: Ready for approval
    API-->>UI: Approval task
    Manager->>UI: Approve
    UI->>API: Approval decision
    API->>ERP: Create vendor bill
    ERP-->>API: Odoo/mock bill ID
    API->>DB: Store state and audit event
    API-->>UI: Posted successfully
```

## Processing guarantees

1. Invoice files are validated and written to encrypted object storage.
2. The extraction adapter returns normalized supplier, date, TRN, subtotal, VAT and total fields.
3. Domain rules validate UAE TRN shape, 5% VAT calculation and duplicate fingerprints.
4. High-confidence invoices enter the approval queue; exceptions enter the attention queue.
5. An approved invoice is posted to Odoo as a vendor bill.
6. Every state change creates an immutable audit event; failed Odoo operations can be retried.

The repository runs in deterministic demo mode by default. Production adapters are activated only through environment configuration, keeping credentials out of source control.
