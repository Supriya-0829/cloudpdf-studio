# CloudPDF Studio — Cloud-Based PDF Generation System

A clean, runnable full-stack **Cloud-Based PDF Generation System** built with a clear **Backend + Frontend** architecture, public website, login/registration system, **6 interactive dashboards**, **10 richly styled PDF templates**, background worker queue, S3-style object storage with HMAC presigned URLs, and REST API keys.

---

## Features at a Glance

- **Public SaaS Website (`/`)**: Hero showcase, feature grid, cloud architecture flow, all 10 template previews, and pricing tiers.
- **Authentication UI (`/login`, `/register`)**: Split-screen Sign In & Create Account page with PBKDF2-HMAC-SHA256 password hashing, secure HTTP-only session cookies, and one-click demo buttons.
- **6 Dedicated Dashboards (`/app`)**:
  1. **Overview Dashboard** — KPI cards, storage quota bar, 7-day generation chart, quick-launch templates, and recent documents.
  2. **Template Studio** — Searchable & filterable gallery of 10 templates + split-pane live form editor, optional raw JSON toggle, and **live embedded PDF preview**.
  3. **Job Queue Dashboard** — Monitor async `QUEUED`, `PROCESSING`, `COMPLETED`, and `DEAD_LETTER` jobs with auto-refresh, retry, inspect payload, and delete.
  4. **Cloud Storage Vault** — Object storage browser with SHA-256 ETags, PDF preview modal, and 15-minute **HMAC presigned URL generator**.
  5. **Analytics Dashboard** — Template usage bars, status donut chart, 10-day throughput trend, latency metrics, and **CSV report export**.
  6. **Admin & Cloud Ops Dashboard** *(Admin role)* — Multi-tenant user management (suspend/activate), live worker pool health, cluster storage totals, and global job audit feed.
  - Plus **API Keys & Profile** view with copy/regenerate `X-API-Key` and ready-to-use `cURL` examples.
- **10 Built-In PDF Templates**:
  1. Cloud SaaS Invoice (`invoice`)
  2. Executive Analytics Report (`report`)
  3. Achievement Certificate (`certificate`)
  4. Payment Receipt (`receipt`)
  5. Modern Two-Column Resume (`resume`)
  6. Project Proposal (`proposal`)
  7. Official Business Letter (`letter`)
  8. Event Pass & Ticket with Vector Barcode (`ticket`)
  9. Employee Salary Slip (`payslip`)
  10. Custom Document Studio with Accent Color & Image Upload (`custom`)

---

## Project Structure

```text
cloud pdf/
├── cloud pdf.code-workspace        # Open this in VS Code
├── .vscode/                        # Run/Debug (F5) & pytest configs
├── run.py                          # Single command entrypoint
├── requirements.txt                # Minimal dependencies (Flask, Pillow, pytest)
├── backend/
│   ├── app.py                      # Flask app factory & page routes
│   ├── config.py                   # Environment-driven configuration
│   ├── database.py                 # SQLite schema, password hashing & demo seed data
│   ├── auth.py                     # Session + X-API-Key auth, role guards & rate limiter
│   ├── storage.py                  # S3-style object storage & HMAC presigned URLs
│   ├── queue.py                    # Durable SQLite async job queue (retries + DLQ)
│   ├── worker.py                   # Multi-threaded background worker pool
│   ├── pdf_engine/
│   │   ├── canvas.py               # Pure-Python PDF 1.4 vector, table, chart & image engine
│   │   └── templates.py            # All 10 templates + dynamic form schemas
│   └── routes/
│       ├── auth_routes.py          # /api/auth/*
│       ├── template_routes.py      # /api/templates/*
│       ├── job_routes.py           # /api/jobs/* & /api/pdf/render
│       ├── storage_routes.py       # /api/storage/*
│       └── dashboard_routes.py     # /api/dashboard/*
├── frontend/
│   ├── templates/
│   │   ├── landing.html            # Public website
│   │   ├── login.html              # Login & registration UI
│   │   └── app.html                # Multi-dashboard SPA shell
│   └── static/
│       ├── css/styles.css          # Modern responsive SaaS design system
│       └── js/
│           ├── api.js              # Fetch helper, formatting, modal & toast utilities
│           ├── charts.js           # Zero-dependency SVG charts
│           └── app.js              # All dashboards & live split-pane Template Studio
└── tests/
    └── test_app.py                 # Automated end-to-end pytest suite
```

---

## Quick Start

```bash
cd cloudpdf-studio
pip install -r requirements.txt
python3 run.py
```

Open in your browser:
- **Website:** http://127.0.0.1:5050/
- **Login Page:** http://127.0.0.1:5050/login
- **Dashboard Console:** http://127.0.0.1:5050/app

## Run the Streamlit PDF Studio

The hosted Streamlit interface lets you customize any built-in template and download a generated PDF:

```bash
streamlit run streamlit_app.py
```

### Demo Accounts
| Role | Email | Password |
| :--- | :--- | :--- |
| **Administrator** | `admin@cloudpdf.io` | `admin123` |
| **Standard User** | `supriya@cloudpdf.io` | `demo123` |

---

## Run Automated Tests

```bash
cd cloudpdf-studio
pytest -v
```
