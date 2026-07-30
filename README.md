# LedgerOps AI

**Invoices in. Odoo-ready entries out.**

LedgerOps AI is a production-oriented invoice automation platform for finance teams using Odoo. It extracts invoice data, validates UAE VAT, prevents duplicates, routes human approvals, creates Odoo vendor bills and preserves a complete audit trail.

![LedgerOps AI social card](public/og.png)

## Live demo

| Service | Public URL |
| --- | --- |
| Finance dashboard | [Open LedgerOps AI](https://ledgerops-ai-gold.vercel.app) |
| Interactive API docs | [OpenAPI / Swagger](https://ledgerops-ai-api.vercel.app/docs) |
| Backend health | [Health endpoint](https://ledgerops-ai-api.vercel.app/health) |

The public portfolio deployment uses Vercel for the React and FastAPI services,
Neon PostgreSQL for durable workflow records, and safe mock mode for Odoo. The
OCR adapter is deterministic in demo mode, so the complete workflow can be
evaluated without paid AI or ERP credentials.

## Product tour

### Finance operations dashboard

![LedgerOps AI dashboard overview](docs/screenshots/dashboard-overview.png)

### Guided invoice ingestion

![LedgerOps AI invoice upload workflow](docs/screenshots/invoice-upload.png)

## Portfolio highlights

- AI/OCR adapter architecture with a deterministic local demo extractor
- Supplier TRN, 5% UAE VAT and duplicate validation
- Human approval and exception-review workflow
- Odoo JSON-RPC vendor-bill integration with mock-safe mode
- FastAPI, SQLAlchemy and documented OpenAPI endpoints
- Responsive Next.js/React finance operations dashboard
- Docker Compose stack with Redis and n8n
- AWS ECS Fargate, ECR, S3, ALB and CloudWatch infrastructure in Terraform
- GitHub Actions CI plus Vercel and AWS deployment workflows
- Secret-free configuration and automated backend/frontend checks

## Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 19, Next.js 16, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, SQLAlchemy, Pydantic |
| Hosted data | Neon PostgreSQL |
| Local data | SQLite with an upgrade path to PostgreSQL |
| AI/OCR | Azure Document Intelligence or AWS Textract, OpenAI validation |
| ERP | Odoo JSON-RPC adapter with safe mock mode |
| Automation | n8n, Redis |
| Cloud | AWS ECS Fargate, ECR, S3, ALB, CloudWatch |
| Delivery | Docker, Terraform, GitHub Actions, Vercel |

## Workflow

```mermaid
flowchart LR
    U[Upload PDF or image] --> X[OCR and field extraction]
    X --> V[Supplier, TRN and UAE VAT validation]
    V --> D{Duplicate?}
    D -- Yes --> E[Exception review]
    D -- No --> A[Manager approval]
    A --> O[Odoo vendor bill adapter]
    O --> N[Notification]
    X & V & D & A & O --> H[(Immutable audit history)]
    O -- Failure --> R[Retry queue]
    R --> O
```

The detailed [system architecture](docs/architecture.md) documents both the
currently deployed portfolio topology and the AWS production target.

## Run the demo

Prerequisites: Node.js 22+ and Python 3.12.

```bash
cp .env.example .env
npm install
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

In another terminal:

```bash
npm run dev
```

Open the frontend URL printed by the development server. API docs are at `http://localhost:8000/docs`.

For the complete containerized environment:

```bash
docker compose up --build
```

This starts the dashboard, API, Redis and n8n. Demo mode uses deterministic extraction and mock Odoo posting, so no paid account is required.

## Quality checks

```bash
npm run build
npm run lint
npm run backend:test
```

## Production configuration

Copy `.env.example` and provide only the integrations you enable. Never commit `.env`, Odoo credentials, cloud credentials or service-role keys.

The hosted demo needs no Odoo account because `ODOO_MOCK=true`. Optional
production integrations are:

- Odoo staging/production instance
- AWS account with a GitHub OIDC role
- Azure Document Intelligence or AWS Textract
- OpenAI or Azure OpenAI
- n8n Cloud or the included self-hosted deployment

Terraform in `infra/terraform` is safe to plan before apply; secret values are
referenced from AWS Secrets Manager rather than stored in source.

## API

- `GET /health`
- `GET /api/v1/dashboard`
- `GET /api/v1/invoices`
- `POST /api/v1/invoices/upload`
- `POST /api/v1/invoices/{id}/approve`
- `POST /api/v1/invoices/{id}/retry`
- `GET /api/v1/invoices/{id}/audit`
- `GET /api/v1/analytics/monthly-spend`

## Security posture

- File type and size enforcement
- Non-root containers
- Private, encrypted and versioned invoice bucket
- Secrets Manager injection into ECS
- Least-privilege task roles
- GitHub OIDC instead of long-lived AWS keys
- Immutable audit events for financial workflow changes
- CORS allowlist and environment-separated configuration
