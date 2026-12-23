"""Catalog and renderers for 10 richly styled CloudPDF Studio templates."""

from __future__ import annotations

import hashlib
import textwrap
from typing import Any, Callable, Dict, List, Tuple

from backend.pdf_engine.canvas import (
    CONTENT_WIDTH,
    MARGIN_X,
    PAGE_HEIGHT,
    PAGE_WIDTH,
    PDFCanvas,
    RenderResult,
    hex_to_rgb,
    html_to_text,
)

# ---------------------------------------------------------------------------
# Template Catalog (metadata + dynamic UI form fields + sample payload)
# ---------------------------------------------------------------------------

TEMPLATE_CATALOG: Dict[str, Dict[str, Any]] = {
    "invoice": {
        "id": "invoice",
        "name": "Cloud SaaS Invoice",
        "category": "Billing",
        "accent": "#1e3a8a",
        "badge": "Popular",
        "description": "Itemized invoice with tax calculation, discount support, status badge, and totals summary.",
        "fields": [
            {"key": "company_name", "label": "Company Name", "type": "text"},
            {"key": "company_address", "label": "Company Address", "type": "text"},
            {"key": "invoice_number", "label": "Invoice Number", "type": "text"},
            {"key": "status", "label": "Status", "type": "select", "options": ["UNPAID", "PAID", "PENDING", "OVERDUE"]},
            {"key": "customer_name", "label": "Customer Name", "type": "text"},
            {"key": "customer_email", "label": "Customer Email", "type": "text"},
            {"key": "issue_date", "label": "Issue Date", "type": "text"},
            {"key": "due_date", "label": "Due Date", "type": "text"},
            {"key": "currency", "label": "Currency Symbol", "type": "text"},
            {"key": "tax_rate", "label": "Tax Rate (0.18 = 18%)", "type": "number"},
            {"key": "discount", "label": "Discount Amount", "type": "number"},
            {"key": "items_text", "label": "Line Items (Description | Qty | Unit Price)", "type": "textarea"},
            {"key": "notes", "label": "Payment Notes", "type": "textarea"},
        ],
        "sample_payload": {
            "company_name": "Nimbus Cloud Services Inc.",
            "company_address": "500 Cloud Way, San Francisco, CA 94107",
            "invoice_number": "INV-2026-1042",
            "status": "PAID",
            "customer_name": "Acme Analytics Pvt Ltd",
            "customer_email": "billing@acmeanalytics.io",
            "issue_date": "2026-12-22",
            "due_date": "2027-01-06",
            "currency": "$",
            "tax_rate": 0.18,
            "discount": 20.0,
            "items_text": (
                "Kubernetes Worker Nodes (4 vCPU, 16GB) | 2 | 120.00\n"
                "S3 Object Storage & Signed CDN (500GB) | 1 | 45.00\n"
                "CloudPDF API Render Quota (250k PDFs) | 1 | 75.00"
            ),
            "notes": "Thank you for building on Nimbus Cloud. Payment received via corporate card.",
        },
    },
    "report": {
        "id": "report",
        "name": "Executive Analytics Report",
        "category": "Analytics",
        "accent": "#0f172a",
        "badge": "Charts",
        "description": "Engineering or business report featuring KPI summary cards, vector bar chart, sections, and table.",
        "fields": [
            {"key": "title", "label": "Report Title", "type": "text"},
            {"key": "subtitle", "label": "Subtitle", "type": "text"},
            {"key": "author", "label": "Author / Team", "type": "text"},
            {"key": "date", "label": "Report Date", "type": "text"},
            {"key": "kpi_text", "label": "KPI Cards (Label | Value)", "type": "textarea"},
            {"key": "summary", "label": "Executive Summary", "type": "textarea"},
            {"key": "findings", "label": "Key Findings", "type": "textarea"},
            {"key": "chart_text", "label": "Bar Chart Data (Label | Numeric Value)", "type": "textarea"},
            {"key": "table_text", "label": "Table Rows (Col1 | Col2 | Col3 | Col4)", "type": "textarea"},
        ],
        "sample_payload": {
            "title": "Q4 Cloud Platform Performance Report",
            "subtitle": "Distributed PDF Pipeline Latency, Throughput & Cost Review",
            "author": "Platform Engineering Team",
            "date": "December 22, 2026",
            "kpi_text": "Monthly PDFs | 428,900\nP95 Latency | 68 ms\nAvailability | 99.98%",
            "summary": (
                "Decoupling HTTP ingress from CPU-bound PDF rendering via an asynchronous worker queue reduced "
                "peak API tail latency by 64% while lowering idle compute expenditure by 31%."
            ),
            "findings": (
                "Auto-scaling workers handled batch invoicing bursts up to 1,450 documents per minute with zero "
                "dropped tasks. Object storage presigned URLs offloaded 92% of download bandwidth from app pods."
            ),
            "chart_text": "Invoices | 142\nReports | 96\nReceipts | 84\nCertificates | 62\nResumes | 45",
            "table_text": (
                "Region | Queue Depth | Avg ms | SLA\n"
                "us-east-1 | 12 | 41.2 | 99.99%\n"
                "eu-west-1 | 5 | 47.8 | 99.97%\n"
                "ap-south-1 | 8 | 50.4 | 99.98%"
            ),
        },
    },
    "certificate": {
        "id": "certificate",
        "name": "Achievement Certificate",
        "category": "Education",
        "accent": "#92400e",
        "badge": "Print Ready",
        "description": "Formal double-bordered award certificate with gold emblem seal, signatures, and credential ID.",
        "fields": [
            {"key": "organization", "label": "Issuing Organization", "type": "text"},
            {"key": "title", "label": "Certificate Heading", "type": "text"},
            {"key": "recipient", "label": "Recipient Name", "type": "text"},
            {"key": "course", "label": "Course / Achievement", "type": "text"},
            {"key": "description", "label": "Citation Line", "type": "textarea"},
            {"key": "date", "label": "Date Awarded", "type": "text"},
            {"key": "instructor", "label": "Authorized Signatory", "type": "text"},
            {"key": "signatory_title", "label": "Signatory Title", "type": "text"},
            {"key": "credential_id", "label": "Credential ID", "type": "text"},
        ],
        "sample_payload": {
            "organization": "Cloud Computing Academy",
            "title": "CERTIFICATE OF EXCELLENCE",
            "recipient": "Supriya A.",
            "course": "Cloud-Native Distributed Systems Architecture",
            "description": "for demonstrating outstanding mastery in microservices, object storage, and scalable cloud PDF systems",
            "date": "December 22, 2026",
            "instructor": "Dr. A. Sharma",
            "signatory_title": "Program Director",
            "credential_id": "CCA-2026-CLOUD-8841",
        },
    },
    "receipt": {
        "id": "receipt",
        "name": "Payment Receipt",
        "category": "Billing",
        "accent": "#065f46",
        "badge": "Verified",
        "description": "Compact emerald transaction receipt with status badge, payment details, and verification ID.",
        "fields": [
            {"key": "merchant", "label": "Merchant Name", "type": "text"},
            {"key": "receipt_id", "label": "Receipt ID", "type": "text"},
            {"key": "status", "label": "Payment Status", "type": "select", "options": ["PAID", "REFUNDED", "AUTHORIZED"]},
            {"key": "timestamp", "label": "Date & Time", "type": "text"},
            {"key": "payer", "label": "Paid By", "type": "text"},
            {"key": "payer_email", "label": "Payer Email", "type": "text"},
            {"key": "method", "label": "Payment Method", "type": "text"},
            {"key": "description", "label": "Description", "type": "text"},
            {"key": "subtotal", "label": "Subtotal", "type": "text"},
            {"key": "tax", "label": "Tax", "type": "text"},
            {"key": "total", "label": "Total Paid", "type": "text"},
            {"key": "transaction_ref", "label": "Transaction Reference", "type": "text"},
        ],
        "sample_payload": {
            "merchant": "CloudPDF Studio Billing",
            "receipt_id": "RCPT-2026-9081",
            "status": "PAID",
            "timestamp": "2026-12-22 14:30 UTC",
            "payer": "Acme Analytics Pvt Ltd",
            "payer_email": "finance@acmeanalytics.io",
            "method": "Visa ending in 4242",
            "description": "CloudPDF Studio Pro Plan (Monthly)",
            "subtotal": "$49.00",
            "tax": "$8.82",
            "total": "$57.82",
            "transaction_ref": "ch_3Q9xLm2CloudPDF88",
        },
    },
    "resume": {
        "id": "resume",
        "name": "Modern Two-Column Resume",
        "category": "HR & Career",
        "accent": "#1d4ed8",
        "badge": "New",
        "description": "Clean two-column CV with tinted sidebar, skill proficiency bars, experience, education, and projects.",
        "fields": [
            {"key": "full_name", "label": "Full Name", "type": "text"},
            {"key": "role", "label": "Professional Headline", "type": "text"},
            {"key": "email", "label": "Email", "type": "text"},
            {"key": "phone", "label": "Phone", "type": "text"},
            {"key": "location", "label": "Location", "type": "text"},
            {"key": "website", "label": "Portfolio / GitHub", "type": "text"},
            {"key": "summary", "label": "Profile Summary", "type": "textarea"},
            {"key": "skills_text", "label": "Skills (Skill | Level 1-100)", "type": "textarea"},
            {"key": "experience_text", "label": "Experience (Role | Company | Period | Summary)", "type": "textarea"},
            {"key": "education_text", "label": "Education (Degree | Institution | Year)", "type": "textarea"},
            {"key": "projects_text", "label": "Projects (Name | Tech Stack | Highlight)", "type": "textarea"},
        ],
        "sample_payload": {
            "full_name": "Supriya A.",
            "role": "Cloud & Full-Stack Software Engineer",
            "email": "supriya@cloudpdf.io",
            "phone": "+91 98765 43210",
            "location": "Bengaluru, India",
            "website": "github.com/supriya-cloud",
            "summary": (
                "Engineer focused on scalable Python backends, cloud-native document pipelines, and crisp web "
                "interfaces. Experienced in designing reliable APIs, queue workers, and observability dashboards."
            ),
            "skills_text": "Python & Flask | 92\nCloud Architecture | 88\nSQL & SQLite | 86\nJavaScript & UI | 82\nDocker & K8s | 78",
            "experience_text": (
                "Software Engineer | Nimbus Cloud | 2024 - Present | Built async PDF generation microservice processing 50k+ daily docs with 99.98% SLA.\n"
                "Backend Intern | Horizon Labs | 2023 - 2024 | Implemented JWT auth, REST APIs, and automated pytest CI workflows."
            ),
            "education_text": "B.E. Computer Science | National Institute of Technology | 2020 - 2024",
            "projects_text": (
                "CloudPDF Studio | Flask, SQLite, PDF 1.4 | Multi-dashboard SaaS app with 10 dynamic templates.\n"
                "Telemetry Pulse | Python, Prometheus | Real-time worker pool autoscaling and SLA tracker."
            ),
        },
    },
    "proposal": {
        "id": "proposal",
        "name": "Project Proposal",
        "category": "Business",
        "accent": "#0f766e",
        "badge": "Business",
        "description": "Client-ready project proposal with executive overview, deliverables table, pricing, and sign-off.",
        "fields": [
            {"key": "title", "label": "Proposal Title", "type": "text"},
            {"key": "client", "label": "Prepared For (Client)", "type": "text"},
            {"key": "vendor", "label": "Prepared By", "type": "text"},
            {"key": "date", "label": "Proposal Date", "type": "text"},
            {"key": "valid_until", "label": "Valid Until", "type": "text"},
            {"key": "overview", "label": "Project Overview", "type": "textarea"},
            {"key": "deliverables_text", "label": "Deliverables (Phase | Deliverable | Timeline | Cost)", "type": "textarea"},
            {"key": "total_investment", "label": "Total Investment", "type": "text"},
            {"key": "terms", "label": "Terms & Next Steps", "type": "textarea"},
        ],
        "sample_payload": {
            "title": "Enterprise Cloud Document Automation Proposal",
            "client": "Vertex Retail Group",
            "vendor": "CloudPDF Studio Solutions",
            "date": "December 22, 2026",
            "valid_until": "January 31, 2027",
            "overview": (
                "We propose deploying a dedicated CloudPDF Studio cluster to automate invoice, shipping label, and "
                "monthly analytics PDF generation across 14 regional stores with full auditability and SLA monitoring."
            ),
            "deliverables_text": (
                "Phase 1 | Discovery & Template Design | Week 1-2 | $4,500\n"
                "Phase 2 | Cloud Queue & API Integration | Week 3-5 | $8,200\n"
                "Phase 3 | Load Testing & Go-Live Support | Week 6 | $2,800"
            ),
            "total_investment": "$15,500",
            "terms": "50% upon kickoff, 50% on production acceptance. Includes 90 days of priority engineering support.",
        },
    },
    "letter": {
        "id": "letter",
        "name": "Official Business Letter",
        "category": "Business",
        "accent": "#334155",
        "badge": "Formal",
        "description": "Clean corporate letterhead with recipient block, reference number, subject line, and signature.",
        "fields": [
            {"key": "sender_org", "label": "Organization / Letterhead", "type": "text"},
            {"key": "sender_address", "label": "Sender Address & Contact", "type": "text"},
            {"key": "date", "label": "Date", "type": "text"},
            {"key": "reference", "label": "Reference No.", "type": "text"},
            {"key": "recipient_name", "label": "Recipient Name", "type": "text"},
            {"key": "recipient_org", "label": "Recipient Organization", "type": "text"},
            {"key": "recipient_address", "label": "Recipient Address", "type": "text"},
            {"key": "subject", "label": "Subject", "type": "text"},
            {"key": "salutation", "label": "Salutation", "type": "text"},
            {"key": "body", "label": "Letter Body", "type": "textarea"},
            {"key": "closing", "label": "Closing", "type": "text"},
            {"key": "sender_name", "label": "Signatory Name", "type": "text"},
            {"key": "sender_title", "label": "Signatory Title", "type": "text"},
        ],
        "sample_payload": {
            "sender_org": "NIMBUS CLOUD TECHNOLOGIES",
            "sender_address": "500 Cloud Way, San Francisco, CA 94107  |  hello@nimbuscloud.io",
            "date": "December 22, 2026",
            "reference": "REF/NCT/2026/409",
            "recipient_name": "Ms. Priya Nair",
            "recipient_org": "Acme Analytics Pvt Ltd",
            "recipient_address": "42 Innovation Park, Bengaluru 560103",
            "subject": "Confirmation of Enterprise SLA Upgrade",
            "salutation": "Dear Ms. Nair,",
            "body": (
                "We are pleased to confirm that your organization has been successfully upgraded to the CloudPDF "
                "Studio Enterprise tier effective January 1, 2027.\n\n"
                "Your dedicated worker pool now guarantees 99.98% uptime, priority queue execution, encrypted object "
                "storage retention for 90 days, and 24/7 engineering escalation support.\n\n"
                "Please feel free to contact your account architect if you require custom template onboarding or "
                "integration assistance."
            ),
            "closing": "Sincerely,",
            "sender_name": "Alex Morgan",
            "sender_title": "VP of Cloud Operations",
        },
    },
    "ticket": {
        "id": "ticket",
        "name": "Event Pass & Ticket",
        "category": "Events",
        "accent": "#6d28d9",
        "badge": "Barcode",
        "description": "Stylish event pass / boarding ticket with perforated divider, seat details, and vector barcode.",
        "fields": [
            {"key": "event_name", "label": "Event Name", "type": "text"},
            {"key": "organizer", "label": "Organizer", "type": "text"},
            {"key": "ticket_type", "label": "Pass Type", "type": "select", "options": ["VIP ACCESS", "GENERAL ADMISSION", "SPEAKER PASS", "EARLY BIRD"]},
            {"key": "attendee_name", "label": "Attendee Name", "type": "text"},
            {"key": "date", "label": "Event Date", "type": "text"},
            {"key": "time", "label": "Doors Open", "type": "text"},
            {"key": "venue", "label": "Venue", "type": "text"},
            {"key": "gate", "label": "Gate / Zone", "type": "text"},
            {"key": "seat", "label": "Seat / Table", "type": "text"},
            {"key": "ticket_code", "label": "Ticket Code", "type": "text"},
            {"key": "notes", "label": "Check-in Instructions", "type": "textarea"},
        ],
        "sample_payload": {
            "event_name": "Cloud Summit India 2027",
            "organizer": "Cloud Native Community",
            "ticket_type": "VIP ACCESS",
            "attendee_name": "Supriya A.",
            "date": "February 14, 2027",
            "time": "08:30 AM IST",
            "venue": "Grand Convention Centre, Bengaluru",
            "gate": "Gate B - North Hall",
            "seat": "Row A - Seat 12",
            "ticket_code": "CSI-2027-VIP-94821",
            "notes": "Please carry a valid photo ID. Show this digital or printed ticket barcode at the registration desk.",
        },
    },
    "payslip": {
        "id": "payslip",
        "name": "Employee Salary Slip",
        "category": "HR & Career",
        "accent": "#0369a1",
        "badge": "HR",
        "description": "Structured monthly payroll slip with employee details, earnings vs deductions, and net pay box.",
        "fields": [
            {"key": "company_name", "label": "Company Name", "type": "text"},
            {"key": "pay_period", "label": "Pay Period", "type": "text"},
            {"key": "employee_name", "label": "Employee Name", "type": "text"},
            {"key": "employee_id", "label": "Employee ID", "type": "text"},
            {"key": "department", "label": "Department", "type": "text"},
            {"key": "designation", "label": "Designation", "type": "text"},
            {"key": "bank_account", "label": "Bank Account (Masked)", "type": "text"},
            {"key": "currency", "label": "Currency Symbol", "type": "text"},
            {"key": "earnings_text", "label": "Earnings (Label | Amount)", "type": "textarea"},
            {"key": "deductions_text", "label": "Deductions (Label | Amount)", "type": "textarea"},
            {"key": "notes", "label": "Payroll Note", "type": "text"},
        ],
        "sample_payload": {
            "company_name": "Nimbus Cloud Services Pvt Ltd",
            "pay_period": "December 2026",
            "employee_name": "Supriya A.",
            "employee_id": "EMP-2048",
            "department": "Cloud Engineering",
            "designation": "Software Engineer",
            "bank_account": "XXXX-XXXX-4821",
            "currency": "$",
            "earnings_text": "Basic Salary | 4200\nHouse Rent Allowance | 1200\nCloud On-Call Allowance | 350\nPerformance Bonus | 450",
            "deductions_text": "Income Tax (TDS) | 680\nProvident Fund | 320\nHealth Insurance | 120",
            "notes": "This is a system-generated salary slip and does not require a physical signature.",
        },
    },
    "custom": {
        "id": "custom",
        "name": "Custom Document Studio",
        "category": "General",
        "accent": "#4f46e5",
        "badge": "Flexible",
        "description": "Build any custom branded document with chosen accent color, HTML/text content, sections, and optional image.",
        "fields": [
            {"key": "title", "label": "Document Title", "type": "text"},
            {"key": "subtitle", "label": "Subtitle", "type": "text"},
            {"key": "author", "label": "Author", "type": "text"},
            {"key": "date", "label": "Date", "type": "text"},
            {"key": "accent_color", "label": "Accent Color", "type": "color"},
            {"key": "body", "label": "Main Body (Plain Text or Basic HTML)", "type": "textarea"},
            {"key": "sections_text", "label": "Extra Sections (Heading :: Paragraph, blank line between)", "type": "textarea"},
            {"key": "image", "label": "Optional Image Upload (PNG/JPG)", "type": "image"},
        ],
        "sample_payload": {
            "title": "Cloud Architecture Design Brief",
            "subtitle": "Custom branded document rendered with CloudPDF Studio",
            "author": "Supriya A.",
            "date": "December 22, 2026",
            "accent_color": "#4f46e5",
            "body": (
                "<p>This flexible template accepts plain text or simple HTML tags such as headings, paragraphs, "
                "and bullet lists. You can also customize the header accent color and attach an image.</p>"
                "<ul><li>Instant vector PDF generation</li><li>Presigned cloud storage links</li>"
                "<li>Reusable templates for teams</li></ul>"
            ),
            "sections_text": (
                "Deployment Notes :: All generated documents are stored with SHA-256 checksums and served securely.\n\n"
                "Next Steps :: Share this brief with stakeholders or archive it inside the Cloud Storage Vault."
            ),
            "image": "",
        },
    },
}


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def _parse_pipe_rows(raw: Any, min_cols: int = 2) -> List[List[str]]:
    if isinstance(raw, list):
        return [[str(c).strip() for c in row] for row in raw if isinstance(row, (list, tuple))]
    rows: List[List[str]] = []
    for line in str(raw or "").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= min_cols:
            rows.append(parts)
    return rows


def _to_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(str(val).replace(",", "").replace("$", "").strip())
    except ValueError:
        return default


# ---------------------------------------------------------------------------
# Individual Template Renderers
# ---------------------------------------------------------------------------

def _render_invoice(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    navy = (0.09, 0.21, 0.45)
    canvas.draw_rect(0, PAGE_HEIGHT - 114, PAGE_WIDTH, 114, fill_rgb=navy)
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 46, str(data.get("company_name", "Nimbus Cloud Inc.")), size=19, font="F2", rgb=(1, 1, 1))
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 66, str(data.get("company_address", "")), size=9.2, font="F1", rgb=(0.80, 0.87, 0.96))
    canvas.draw_text(PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - 46, "INVOICE", size=22, font="F2", rgb=(0.56, 0.81, 1.0), align="right")
    canvas.draw_text(PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - 66, f"#{data.get('invoice_number', 'INV-001')}", size=10.5, font="F3", rgb=(1, 1, 1), align="right")

    status = str(data.get("status", "UNPAID")).upper()
    badge_color = (0.06, 0.56, 0.36) if status == "PAID" else ((0.76, 0.24, 0.20) if status == "OVERDUE" else (0.82, 0.54, 0.08))
    canvas.draw_badge(PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - 96, status, bg_rgb=badge_color, align="right")

    canvas.cursor_y = PAGE_HEIGHT - 144
    canvas.draw_text(MARGIN_X, canvas.cursor_y, "BILL TO", size=8.5, font="F2", rgb=(0.45, 0.50, 0.58))
    canvas.draw_text(PAGE_WIDTH - 210, canvas.cursor_y, "INVOICE DETAILS", size=8.5, font="F2", rgb=(0.45, 0.50, 0.58))
    canvas.cursor_y -= 16
    canvas.draw_text(MARGIN_X, canvas.cursor_y, str(data.get("customer_name", "Valued Customer")), size=12, font="F2")
    canvas.draw_text(PAGE_WIDTH - 210, canvas.cursor_y, f"Issue Date: {data.get('issue_date', '-')}", size=9.5)
    canvas.cursor_y -= 15
    canvas.draw_text(MARGIN_X, canvas.cursor_y, str(data.get("customer_email", "")), size=9.5, rgb=(0.36, 0.41, 0.49))
    canvas.draw_text(PAGE_WIDTH - 210, canvas.cursor_y, f"Due Date:   {data.get('due_date', '-')}", size=9.5)

    canvas.cursor_y -= 30
    currency = str(data.get("currency", "$"))
    rows: List[List[str]] = []
    subtotal = 0.0

    # Support either structured `items` list or friendly `items_text` textarea
    if isinstance(data.get("items"), list) and data["items"]:
        for item in data["items"]:
            qty = _to_float(item.get("qty", 1), 1.0)
            price = _to_float(item.get("unit_price", 0), 0.0)
            line_total = qty * price
            subtotal += line_total
            rows.append([str(item.get("description", "Service")), f"{qty:g}", f"{currency}{price:,.2f}", f"{currency}{line_total:,.2f}"])
    else:
        for parts in _parse_pipe_rows(data.get("items_text", ""), min_cols=3):
            qty = _to_float(parts[1], 1.0)
            price = _to_float(parts[2], 0.0)
            line_total = qty * price
            subtotal += line_total
            rows.append([parts[0], f"{qty:g}", f"{currency}{price:,.2f}", f"{currency}{line_total:,.2f}"])

    if not rows:
        rows.append(["Cloud PDF Generation Service", "1", f"{currency}0.00", f"{currency}0.00"])

    canvas.add_table(
        headers=["Description", "Qty", "Unit Price", "Amount"],
        rows=rows,
        col_widths=[275.0, 55.0, 88.0, 89.28],
        alignments=["left", "right", "right", "right"],
        header_rgb=navy,
    )

    tax_rate = _to_float(data.get("tax_rate", 0.0))
    discount = _to_float(data.get("discount", 0.0))
    taxable = max(0.0, subtotal - discount)
    tax_amount = taxable * tax_rate
    total = taxable + tax_amount

    canvas.ensure_space(106.0)
    box_w = 220.0
    box_x = PAGE_WIDTH - MARGIN_X - box_w
    canvas.draw_rect(box_x, canvas.cursor_y - 88.0, box_w, 96.0, fill_rgb=(0.96, 0.97, 0.99), stroke_rgb=(0.82, 0.87, 0.93))
    canvas.draw_text(box_x + 12, canvas.cursor_y - 10, "Subtotal", size=9.5)
    canvas.draw_text(box_x + box_w - 12, canvas.cursor_y - 10, f"{currency}{subtotal:,.2f}", size=9.5, align="right")
    canvas.draw_text(box_x + 12, canvas.cursor_y - 28, "Discount", size=9.5)
    canvas.draw_text(box_x + box_w - 12, canvas.cursor_y - 28, f"-{currency}{discount:,.2f}", size=9.5, align="right")
    canvas.draw_text(box_x + 12, canvas.cursor_y - 46, f"Tax ({tax_rate * 100:.0f}%)", size=9.5)
    canvas.draw_text(box_x + box_w - 12, canvas.cursor_y - 46, f"{currency}{tax_amount:,.2f}", size=9.5, align="right")
    canvas.draw_line(box_x + 10, canvas.cursor_y - 56, box_x + box_w - 10, canvas.cursor_y - 56, rgb=(0.75, 0.80, 0.88))
    canvas.draw_text(box_x + 12, canvas.cursor_y - 74, "Total Due", size=12, font="F2", rgb=navy)
    canvas.draw_text(box_x + box_w - 12, canvas.cursor_y - 74, f"{currency}{total:,.2f}", size=12, font="F2", rgb=navy, align="right")
    canvas.cursor_y -= 114.0

    if data.get("notes"):
        canvas.add_section_heading("Payment Terms & Notes", accent_rgb=navy)
        canvas.add_wrapped_paragraph(str(data["notes"]))


def _render_report(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    slate = (0.06, 0.13, 0.24)
    blue = (0.14, 0.39, 0.92)
    canvas.draw_rect(0, PAGE_HEIGHT - 124, PAGE_WIDTH, 124, fill_rgb=slate)
    canvas.draw_rect(0, PAGE_HEIGHT - 128, PAGE_WIDTH, 4, fill_rgb=blue)
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 48, str(data.get("title", "Analytics Report"))[:58], size=18.5, font="F2", rgb=(1, 1, 1))
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 70, str(data.get("subtitle", ""))[:85], size=10.5, font="F1", rgb=(0.78, 0.85, 0.95))
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 96, f"Author: {data.get('author', 'Cloud Team')}   |   Date: {data.get('date', '')}", size=9.2, rgb=(0.66, 0.76, 0.88))

    canvas.cursor_y = PAGE_HEIGHT - 154
    kpis = _parse_pipe_rows(data.get("kpi_text", ""), min_cols=2)[:3]
    if kpis:
        gap = 12.0
        cw = (CONTENT_WIDTH - gap * (len(kpis) - 1)) / len(kpis)
        for i, (label, val) in enumerate(kpis):
            cx = MARGIN_X + i * (cw + gap)
            canvas.draw_rect(cx, canvas.cursor_y - 46, cw, 54, fill_rgb=(0.95, 0.97, 1.0), stroke_rgb=(0.78, 0.85, 0.96))
            canvas.draw_rect(cx, canvas.cursor_y + 5, cw, 3, fill_rgb=blue)
            canvas.draw_text(cx + 12, canvas.cursor_y - 12, label.upper()[:22], size=8.0, font="F2", rgb=(0.38, 0.45, 0.56))
            canvas.draw_text(cx + 12, canvas.cursor_y - 34, val[:18], size=15.0, font="F2", rgb=slate)
        canvas.cursor_y -= 72

    if data.get("summary"):
        canvas.add_section_heading("1. Executive Summary", accent_rgb=blue)
        canvas.add_wrapped_paragraph(str(data["summary"]))

    if data.get("findings"):
        canvas.add_section_heading("2. Key Findings", accent_rgb=blue)
        canvas.add_wrapped_paragraph(str(data["findings"]))

    chart_items: List[Tuple[str, float]] = []
    for row in _parse_pipe_rows(data.get("chart_text", ""), min_cols=2):
        chart_items.append((row[0], _to_float(row[1], 0.0)))
    if chart_items:
        canvas.add_section_heading("3. Visual Distribution", accent_rgb=blue)
        canvas.add_bar_chart(chart_items, bar_rgb=blue)

    table_rows = _parse_pipe_rows(data.get("table_text", ""), min_cols=2)
    if len(table_rows) >= 2:
        headers = table_rows[0]
        body_rows = table_rows[1:]
        cw = CONTENT_WIDTH / max(1, len(headers))
        canvas.add_section_heading("4. Regional & Operational Metrics", accent_rgb=blue)
        canvas.add_table(headers=headers, rows=body_rows, col_widths=[cw] * len(headers), header_rgb=slate)


def _render_certificate(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    canvas.show_footer = False
    navy = (0.08, 0.21, 0.42)
    gold = (0.76, 0.58, 0.18)
    cream = (0.995, 0.99, 0.965)

    canvas.draw_rect(22, 30, PAGE_WIDTH - 44, PAGE_HEIGHT - 60, fill_rgb=cream, stroke_rgb=navy, line_width=3.5)
    canvas.draw_rect(34, 42, PAGE_WIDTH - 68, PAGE_HEIGHT - 84, stroke_rgb=gold, line_width=1.4)
    canvas.draw_rect(34, PAGE_HEIGHT - 166, PAGE_WIDTH - 68, 124, fill_rgb=navy)
    canvas.draw_rect(34, PAGE_HEIGHT - 172, PAGE_WIDTH - 68, 6, fill_rgb=gold)

    cx = PAGE_WIDTH / 2.0
    canvas.draw_text(cx, PAGE_HEIGHT - 92, str(data.get("organization", "CLOUD ACADEMY")).upper(), size=13, font="F2", rgb=(0.94, 0.83, 0.48), align="center")
    canvas.draw_text(cx, PAGE_HEIGHT - 132, str(data.get("title", "CERTIFICATE OF EXCELLENCE")), size=22, font="F2", rgb=(1, 1, 1), align="center")

    canvas.draw_text(cx, PAGE_HEIGHT - 238, "THIS CERTIFICATE IS PROUDLY PRESENTED TO", size=10.5, font="F1", rgb=(0.42, 0.46, 0.54), align="center")
    canvas.draw_text(cx, PAGE_HEIGHT - 294, str(data.get("recipient", "Recipient Name")), size=30, font="F4", rgb=navy, align="center")
    canvas.draw_line(120, PAGE_HEIGHT - 310, PAGE_WIDTH - 120, PAGE_HEIGHT - 310, rgb=gold, width=1.6)

    canvas.cursor_y = PAGE_HEIGHT - 352
    desc_lines = textwrap.wrap(str(data.get("description", "for successfully completing the program in")), width=64)
    for line in desc_lines[:3]:
        canvas.draw_text(cx, canvas.cursor_y, line, size=11.5, font="F1", rgb=(0.24, 0.28, 0.35), align="center")
        canvas.cursor_y -= 18

    canvas.cursor_y -= 14
    canvas.draw_text(cx, canvas.cursor_y, str(data.get("course", "Cloud Architecture")), size=16.5, font="F2", rgb=navy, align="center")

    # Decorative gold seal emblem
    seal_y = 250.0
    canvas.draw_circle(cx, seal_y, 38.0, fill_rgb=gold, stroke_rgb=navy, line_width=2.0)
    canvas.draw_circle(cx, seal_y, 30.0, fill_rgb=navy)
    canvas.draw_text(cx, seal_y + 3, "VERIFIED", size=8.0, font="F2", rgb=(0.96, 0.86, 0.52), align="center")
    canvas.draw_text(cx, seal_y - 10, "2026", size=10.0, font="F2", rgb=(1, 1, 1), align="center")

    canvas.draw_text(135, 148, str(data.get("date", "")), size=11.0, font="F2", align="center")
    canvas.draw_line(68, 138, 202, 138, rgb=(0.35, 0.40, 0.48), width=0.9)
    canvas.draw_text(135, 122, "Date Awarded", size=9.0, rgb=(0.45, 0.50, 0.58), align="center")

    canvas.draw_text(PAGE_WIDTH - 135, 148, str(data.get("instructor", "")), size=11.0, font="F2", align="center")
    canvas.draw_line(PAGE_WIDTH - 202, 138, PAGE_WIDTH - 68, 138, rgb=(0.35, 0.40, 0.48), width=0.9)
    canvas.draw_text(PAGE_WIDTH - 135, 122, str(data.get("signatory_title", "Authorized Signatory")), size=9.0, rgb=(0.45, 0.50, 0.58), align="center")

    canvas.draw_text(cx, 72, f"Credential ID: {data.get('credential_id', 'CERT-0001')}", size=9.0, font="F3", rgb=(0.45, 0.50, 0.58), align="center")


def _render_receipt(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    emerald = (0.04, 0.37, 0.27)
    card_x = MARGIN_X + 18
    card_w = CONTENT_WIDTH - 36
    card_top = PAGE_HEIGHT - 84
    card_h = 460

    canvas.draw_rect(card_x, card_top - card_h, card_w, card_h, fill_rgb=(1, 1, 1), stroke_rgb=(0.82, 0.86, 0.91), line_width=1.2)
    canvas.draw_rect(card_x, card_top - 96, card_w, 96, fill_rgb=emerald)
    canvas.draw_text(card_x + 24, card_top - 42, str(data.get("merchant", "CloudPDF Billing")), size=17, font="F2", rgb=(1, 1, 1))
    canvas.draw_text(card_x + 24, card_top - 64, f"Receipt #{data.get('receipt_id', 'RCPT-001')}", size=9.5, font="F3", rgb=(0.80, 0.96, 0.88))
    status = str(data.get("status", "PAID")).upper()
    canvas.draw_badge(card_x + card_w - 24, card_top - 52, status, bg_rgb=(0.13, 0.77, 0.37), align="right")

    rows = [
        ("Timestamp", data.get("timestamp", "")),
        ("Paid By", data.get("payer", "")),
        ("Email", data.get("payer_email", "")),
        ("Payment Method", data.get("method", "")),
        ("Description", data.get("description", "")),
        ("Transaction Ref", data.get("transaction_ref", "")),
        ("Subtotal", data.get("subtotal", "")),
        ("Tax", data.get("tax", "")),
    ]
    y = card_top - 132
    for label, val in rows:
        canvas.draw_text(card_x + 24, y, label, size=9.8, font="F2", rgb=(0.40, 0.45, 0.54))
        canvas.draw_text(card_x + card_w - 24, y, str(val)[:46], size=9.8, font="F1", rgb=(0.10, 0.14, 0.20), align="right")
        canvas.draw_line(card_x + 24, y - 10, card_x + card_w - 24, y - 10, rgb=(0.90, 0.92, 0.95), width=0.6)
        y -= 30

    canvas.draw_rect(card_x + 24, y - 34, card_w - 48, 44, fill_rgb=(0.92, 0.98, 0.95), stroke_rgb=(0.68, 0.89, 0.78))
    canvas.draw_text(card_x + 38, y - 16, "TOTAL AMOUNT PAID", size=11.0, font="F2", rgb=emerald)
    canvas.draw_text(card_x + card_w - 38, y - 16, str(data.get("total", "$0.00")), size=15.0, font="F2", rgb=emerald, align="right")


def _render_resume(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    sidebar_w = 190.0
    accent = (0.11, 0.31, 0.75)
    canvas.draw_rect(0, 0, sidebar_w, PAGE_HEIGHT, fill_rgb=(0.94, 0.96, 0.99))
    canvas.draw_rect(0, PAGE_HEIGHT - 12, sidebar_w, 12, fill_rgb=accent)

    # Sidebar content
    sy = PAGE_HEIGHT - 46
    canvas.draw_text(22, sy, str(data.get("full_name", "Your Name"))[:22], size=17, font="F2", rgb=(0.08, 0.14, 0.26))
    sy -= 18
    for line in textwrap.wrap(str(data.get("role", "Software Engineer")), width=26)[:2]:
        canvas.draw_text(22, sy, line, size=9.5, font="F2", rgb=accent)
        sy -= 13

    sy -= 18
    canvas.draw_text(22, sy, "CONTACT", size=8.5, font="F2", rgb=(0.40, 0.46, 0.56))
    sy -= 5
    canvas.draw_line(22, sy, sidebar_w - 20, sy, rgb=accent, width=0.9)
    sy -= 16
    for field in ["email", "phone", "location", "website"]:
        val = str(data.get(field, "")).strip()
        if val:
            canvas.draw_text(22, sy, val[:28], size=8.6, rgb=(0.20, 0.25, 0.33))
            sy -= 15

    sy -= 18
    canvas.draw_text(22, sy, "SKILLS", size=8.5, font="F2", rgb=(0.40, 0.46, 0.56))
    sy -= 5
    canvas.draw_line(22, sy, sidebar_w - 20, sy, rgb=accent, width=0.9)
    sy -= 16
    for skill_row in _parse_pipe_rows(data.get("skills_text", ""), min_cols=2)[:10]:
        name = skill_row[0][:22]
        level = max(10.0, min(100.0, _to_float(skill_row[1], 70.0)))
        canvas.draw_text(22, sy, name, size=8.7, font="F2", rgb=(0.15, 0.20, 0.28))
        canvas.draw_rect(22, sy - 9, sidebar_w - 44, 5.5, fill_rgb=(0.82, 0.87, 0.94))
        canvas.draw_rect(22, sy - 9, (sidebar_w - 44) * (level / 100.0), 5.5, fill_rgb=accent)
        sy -= 24

    # Main column
    mx = sidebar_w + 26.0
    mw = PAGE_WIDTH - mx - 30.0
    canvas.cursor_y = PAGE_HEIGHT - 50

    if data.get("summary"):
        canvas.add_section_heading("PROFILE", accent_rgb=accent, x=mx, width=mw)
        canvas.add_wrapped_paragraph(str(data["summary"]), size=9.6, max_chars=58, line_height=14.0, x=mx)

    exp_rows = _parse_pipe_rows(data.get("experience_text", ""), min_cols=3)
    if exp_rows:
        canvas.add_section_heading("EXPERIENCE", accent_rgb=accent, x=mx, width=mw)
        for parts in exp_rows:
            role, company, period = parts[0], parts[1], parts[2]
            summary = parts[3] if len(parts) > 3 else ""
            canvas.ensure_space(46)
            canvas.draw_text(mx, canvas.cursor_y, role, size=10.5, font="F2", rgb=(0.08, 0.14, 0.26))
            canvas.draw_text(mx + mw, canvas.cursor_y, period, size=8.5, font="F2", rgb=accent, align="right")
            canvas.cursor_y -= 13
            canvas.draw_text(mx, canvas.cursor_y, company, size=9.2, font="F1", rgb=(0.38, 0.44, 0.54))
            canvas.cursor_y -= 14
            if summary:
                canvas.add_wrapped_paragraph(summary, size=9.2, max_chars=58, line_height=13.0, x=mx, gap_after=8)

    edu_rows = _parse_pipe_rows(data.get("education_text", ""), min_cols=2)
    if edu_rows:
        canvas.add_section_heading("EDUCATION", accent_rgb=accent, x=mx, width=mw)
        for parts in edu_rows:
            degree = parts[0]
            school = parts[1]
            year = parts[2] if len(parts) > 2 else ""
            canvas.ensure_space(32)
            canvas.draw_text(mx, canvas.cursor_y, degree, size=10.2, font="F2", rgb=(0.08, 0.14, 0.26))
            if year:
                canvas.draw_text(mx + mw, canvas.cursor_y, year, size=8.5, font="F2", rgb=accent, align="right")
            canvas.cursor_y -= 13
            canvas.draw_text(mx, canvas.cursor_y, school, size=9.2, rgb=(0.36, 0.42, 0.52))
            canvas.cursor_y -= 18

    proj_rows = _parse_pipe_rows(data.get("projects_text", ""), min_cols=2)
    if proj_rows:
        canvas.add_section_heading("SELECTED PROJECTS", accent_rgb=accent, x=mx, width=mw)
        for parts in proj_rows:
            name = parts[0]
            stack = parts[1]
            desc = parts[2] if len(parts) > 2 else ""
            canvas.ensure_space(38)
            canvas.draw_text(mx, canvas.cursor_y, f"{name}  ({stack})", size=9.8, font="F2", rgb=(0.08, 0.14, 0.26))
            canvas.cursor_y -= 13
            if desc:
                canvas.add_wrapped_paragraph(desc, size=9.1, max_chars=58, line_height=13.0, x=mx, gap_after=6)


def _render_proposal(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    teal = (0.06, 0.46, 0.43)
    dark = (0.05, 0.24, 0.24)
    canvas.draw_rect(0, PAGE_HEIGHT - 134, PAGE_WIDTH, 134, fill_rgb=dark)
    canvas.draw_rect(0, PAGE_HEIGHT - 134, 14, 134, fill_rgb=(0.18, 0.83, 0.75))
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 44, "PROJECT PROPOSAL", size=9.5, font="F2", rgb=(0.45, 0.92, 0.86))
    for i, line in enumerate(textwrap.wrap(str(data.get("title", "Project Proposal")), width=44)[:2]):
        canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 68 - (i * 22), line, size=18, font="F2", rgb=(1, 1, 1))
    canvas.draw_text(
        MARGIN_X,
        PAGE_HEIGHT - 116,
        f"Prepared for: {data.get('client', '')}   |   By: {data.get('vendor', '')}   |   Date: {data.get('date', '')}",
        size=9.0,
        rgb=(0.76, 0.91, 0.89),
    )

    canvas.cursor_y = PAGE_HEIGHT - 166
    canvas.draw_text(MARGIN_X, canvas.cursor_y, f"Proposal Valid Until: {data.get('valid_until', '-')}", size=9.5, font="F2", rgb=teal)
    canvas.cursor_y -= 16

    if data.get("overview"):
        canvas.add_section_heading("Executive Overview", accent_rgb=teal)
        canvas.add_wrapped_paragraph(str(data["overview"]))

    deliv = _parse_pipe_rows(data.get("deliverables_text", ""), min_cols=3)
    if deliv:
        canvas.add_section_heading("Scope & Deliverables", accent_rgb=teal)
        padded = [r[:4] + [""] * max(0, 4 - len(r)) for r in deliv]
        canvas.add_table(
            headers=["Phase", "Deliverable", "Timeline", "Investment"],
            rows=padded,
            col_widths=[78, 250, 92, 87.28],
            alignments=["left", "left", "left", "right"],
            header_rgb=teal,
        )

    canvas.ensure_space(60)
    canvas.draw_rect(MARGIN_X, canvas.cursor_y - 38, CONTENT_WIDTH, 44, fill_rgb=(0.92, 0.98, 0.97), stroke_rgb=(0.64, 0.87, 0.84))
    canvas.draw_text(MARGIN_X + 16, canvas.cursor_y - 18, "ESTIMATED TOTAL INVESTMENT", size=10.5, font="F2", rgb=dark)
    canvas.draw_text(PAGE_WIDTH - MARGIN_X - 16, canvas.cursor_y - 18, str(data.get("total_investment", "$0")), size=15.0, font="F2", rgb=teal, align="right")
    canvas.cursor_y -= 66

    if data.get("terms"):
        canvas.add_section_heading("Terms & Next Steps", accent_rgb=teal)
        canvas.add_wrapped_paragraph(str(data["terms"]))

    canvas.ensure_space(80)
    canvas.cursor_y -= 28
    canvas.draw_line(MARGIN_X, canvas.cursor_y, MARGIN_X + 190, canvas.cursor_y, rgb=(0.45, 0.50, 0.58))
    canvas.draw_text(MARGIN_X, canvas.cursor_y - 14, f"Client Acceptance ({data.get('client', '')})", size=8.8, rgb=(0.42, 0.48, 0.56))
    canvas.draw_line(PAGE_WIDTH - MARGIN_X - 190, canvas.cursor_y, PAGE_WIDTH - MARGIN_X, canvas.cursor_y, rgb=(0.45, 0.50, 0.58))
    canvas.draw_text(PAGE_WIDTH - MARGIN_X - 190, canvas.cursor_y - 14, f"Authorized Signatory ({data.get('vendor', '')})", size=8.8, rgb=(0.42, 0.48, 0.56))


def _render_letter(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    ink = (0.14, 0.19, 0.28)
    canvas.draw_rect(0, PAGE_HEIGHT - 12, PAGE_WIDTH, 12, fill_rgb=ink)
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 48, str(data.get("sender_org", "ORGANIZATION")), size=15, font="F2", rgb=ink)
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 66, str(data.get("sender_address", "")), size=8.8, rgb=(0.42, 0.47, 0.55))
    canvas.draw_line(MARGIN_X, PAGE_HEIGHT - 80, PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - 80, rgb=(0.76, 0.80, 0.86), width=1.0)

    canvas.cursor_y = PAGE_HEIGHT - 114
    canvas.draw_text(MARGIN_X, canvas.cursor_y, str(data.get("date", "")), size=9.8, font="F2")
    canvas.draw_text(PAGE_WIDTH - MARGIN_X, canvas.cursor_y, f"Ref: {data.get('reference', '')}", size=9.0, font="F3", rgb=(0.42, 0.48, 0.56), align="right")

    canvas.cursor_y -= 28
    for line in [data.get("recipient_name"), data.get("recipient_org"), data.get("recipient_address")]:
        if line:
            canvas.draw_text(MARGIN_X, canvas.cursor_y, str(line), size=10.0, font="F2" if line == data.get("recipient_name") else "F1")
            canvas.cursor_y -= 14

    if data.get("subject"):
        canvas.cursor_y -= 14
        canvas.draw_rect(MARGIN_X, canvas.cursor_y - 8, CONTENT_WIDTH, 24, fill_rgb=(0.95, 0.96, 0.98))
        canvas.draw_text(MARGIN_X + 10, canvas.cursor_y, f"Subject: {data['subject']}", size=10.2, font="F2", rgb=ink)
        canvas.cursor_y -= 30

    if data.get("salutation"):
        canvas.draw_text(MARGIN_X, canvas.cursor_y, str(data["salutation"]), size=10.2, font="F1")
        canvas.cursor_y -= 22

    canvas.add_wrapped_paragraph(str(data.get("body", "")), size=10.2, font="F4", max_chars=88, line_height=15.5)

    canvas.cursor_y -= 20
    canvas.draw_text(MARGIN_X, canvas.cursor_y, str(data.get("closing", "Sincerely,")), size=10.2, font="F4")
    canvas.cursor_y -= 44
    canvas.draw_line(MARGIN_X, canvas.cursor_y + 16, MARGIN_X + 150, canvas.cursor_y + 16, rgb=(0.65, 0.70, 0.78))
    canvas.draw_text(MARGIN_X, canvas.cursor_y, str(data.get("sender_name", "")), size=10.5, font="F2", rgb=ink)
    canvas.cursor_y -= 14
    canvas.draw_text(MARGIN_X, canvas.cursor_y, str(data.get("sender_title", "")), size=9.2, rgb=(0.42, 0.47, 0.55))


def _render_ticket(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    purple = (0.37, 0.16, 0.72)
    tx, ty, tw, th = MARGIN_X, PAGE_HEIGHT - 360, CONTENT_WIDTH, 286
    canvas.draw_rect(tx, ty, tw, th, fill_rgb=(1, 1, 1), stroke_rgb=(0.78, 0.74, 0.92), line_width=1.4)
    canvas.draw_rect(tx, ty + th - 84, tw, 84, fill_rgb=purple)
    canvas.draw_text(tx + 22, ty + th - 32, str(data.get("organizer", "EVENT")).upper(), size=8.5, font="F2", rgb=(0.86, 0.78, 1.0))
    canvas.draw_text(tx + 22, ty + th - 58, str(data.get("event_name", "Cloud Conference"))[:38], size=19, font="F2", rgb=(1, 1, 1))
    canvas.draw_badge(tx + tw - 20, ty + th - 54, str(data.get("ticket_type", "GENERAL")), bg_rgb=(0.98, 0.75, 0.14), text_rgb=(0.15, 0.10, 0.02), align="right")

    stub_x = tx + tw - 150
    canvas.draw_line(stub_x, ty, stub_x, ty + th - 84, rgb=(0.72, 0.68, 0.86), width=1.0, dashed=True)

    grid = [
        ("ATTENDEE", data.get("attendee_name", ""), tx + 22, ty + 162),
        ("DATE", data.get("date", ""), tx + 22, ty + 114),
        ("TIME", data.get("time", ""), tx + 195, ty + 114),
        ("VENUE", data.get("venue", ""), tx + 22, ty + 66),
        ("GATE / ZONE", data.get("gate", ""), tx + 22, ty + 20),
        ("SEAT", data.get("seat", ""), tx + 195, ty + 20),
    ]
    for label, val, gx, gy in grid:
        canvas.draw_text(gx, gy + 14, label, size=7.8, font="F2", rgb=(0.48, 0.44, 0.60))
        canvas.draw_text(gx, gy, str(val)[:36], size=11.0, font="F2", rgb=(0.10, 0.12, 0.20))

    # Deterministic vector barcode inside stub
    code = str(data.get("ticket_code", "TICKET-0001"))
    digest = hashlib.sha256(code.encode("utf-8")).digest()
    bx = stub_x + 18
    by = ty + 52
    bar_h = 112
    for i in range(44):
        bit = digest[i % len(digest)]
        if bit % 3 != 0:
            bw = 1.6 if bit % 2 == 0 else 2.6
            canvas.draw_rect(bx, by, bw, bar_h, fill_rgb=(0.08, 0.08, 0.12))
        bx += 2.6
    canvas.draw_text(stub_x + 75, ty + 28, code[:20], size=8.0, font="F3", rgb=(0.28, 0.25, 0.36), align="center")

    canvas.cursor_y = ty - 34
    if data.get("notes"):
        canvas.add_section_heading("Check-In Instructions", accent_rgb=purple)
        canvas.add_wrapped_paragraph(str(data["notes"]))


def _render_payslip(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    sky = (0.02, 0.41, 0.63)
    canvas.draw_rect(0, PAGE_HEIGHT - 102, PAGE_WIDTH, 102, fill_rgb=sky)
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 44, str(data.get("company_name", "Company")), size=18, font="F2", rgb=(1, 1, 1))
    canvas.draw_text(MARGIN_X, PAGE_HEIGHT - 66, "EMPLOYEE SALARY SLIP", size=10.0, font="F2", rgb=(0.78, 0.92, 0.98))
    canvas.draw_text(PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - 54, str(data.get("pay_period", "")), size=13, font="F2", rgb=(1, 1, 1), align="right")

    canvas.cursor_y = PAGE_HEIGHT - 128
    canvas.draw_rect(MARGIN_X, canvas.cursor_y - 68, CONTENT_WIDTH, 76, fill_rgb=(0.95, 0.98, 1.0), stroke_rgb=(0.78, 0.88, 0.95))
    info_left = [
        ("Employee Name", data.get("employee_name", "")),
        ("Employee ID", data.get("employee_id", "")),
        ("Bank Account", data.get("bank_account", "")),
    ]
    info_right = [
        ("Department", data.get("department", "")),
        ("Designation", data.get("designation", "")),
        ("Pay Period", data.get("pay_period", "")),
    ]
    iy = canvas.cursor_y - 12
    for (ll, lv), (rl, rv) in zip(info_left, info_right):
        canvas.draw_text(MARGIN_X + 14, iy, f"{ll}:", size=9.0, font="F2", rgb=(0.35, 0.42, 0.50))
        canvas.draw_text(MARGIN_X + 105, iy, str(lv), size=9.2)
        canvas.draw_text(MARGIN_X + 270, iy, f"{rl}:", size=9.0, font="F2", rgb=(0.35, 0.42, 0.50))
        canvas.draw_text(MARGIN_X + 345, iy, str(rv), size=9.2)
        iy -= 20

    canvas.cursor_y -= 98
    currency = str(data.get("currency", "$"))
    earnings = [(r[0], _to_float(r[1])) for r in _parse_pipe_rows(data.get("earnings_text", ""), min_cols=2)]
    deductions = [(r[0], _to_float(r[1])) for r in _parse_pipe_rows(data.get("deductions_text", ""), min_cols=2)]
    total_earn = sum(v for _, v in earnings)
    total_ded = sum(v for _, v in deductions)
    net_pay = total_earn - total_ded

    rows: List[List[str]] = []
    for i in range(max(len(earnings), len(deductions), 1)):
        el, ev = earnings[i] if i < len(earnings) else ("", None)
        dl, dv = deductions[i] if i < len(deductions) else ("", None)
        rows.append([
            el,
            f"{currency}{ev:,.2f}" if ev is not None else "",
            dl,
            f"{currency}{dv:,.2f}" if dv is not None else "",
        ])
    rows.append(["Total Earnings", f"{currency}{total_earn:,.2f}", "Total Deductions", f"{currency}{total_ded:,.2f}"])

    canvas.add_table(
        headers=["Earnings", "Amount", "Deductions", "Amount"],
        rows=rows,
        col_widths=[170, 83.64, 170, 83.64],
        alignments=["left", "right", "left", "right"],
        header_rgb=sky,
    )

    canvas.ensure_space(68)
    canvas.draw_rect(MARGIN_X, canvas.cursor_y - 44, CONTENT_WIDTH, 50, fill_rgb=(0.91, 0.98, 0.95), stroke_rgb=(0.62, 0.87, 0.76))
    canvas.draw_text(MARGIN_X + 18, canvas.cursor_y - 18, "NET PAYABLE SALARY", size=11.0, font="F2", rgb=(0.04, 0.37, 0.27))
    canvas.draw_text(PAGE_WIDTH - MARGIN_X - 18, canvas.cursor_y - 18, f"{currency}{net_pay:,.2f}", size=17.0, font="F2", rgb=(0.04, 0.37, 0.27), align="right")
    canvas.cursor_y -= 72

    if data.get("notes"):
        canvas.draw_text(MARGIN_X, canvas.cursor_y, str(data["notes"]), size=8.8, rgb=(0.45, 0.50, 0.58))


def _render_custom(canvas: PDFCanvas, data: Dict[str, Any]) -> None:
    accent = hex_to_rgb(str(data.get("accent_color", "#4f46e5")), fallback=(0.31, 0.27, 0.90))
    canvas.draw_rect(0, PAGE_HEIGHT - 122, PAGE_WIDTH, 122, fill_rgb=accent)
    y = PAGE_HEIGHT - 46
    for line in textwrap.wrap(str(data.get("title", "Custom Document")), width=46)[:2]:
        canvas.draw_text(MARGIN_X, y, line, size=18.5, font="F2", rgb=(1, 1, 1))
        y -= 22
    if data.get("subtitle"):
        canvas.draw_text(MARGIN_X, y - 2, str(data["subtitle"])[:78], size=10.2, rgb=(0.88, 0.91, 0.99))
    canvas.draw_text(
        MARGIN_X,
        PAGE_HEIGHT - 102,
        f"Author: {data.get('author', 'CloudPDF User')}   |   Date: {data.get('date', '')}",
        size=9.0,
        rgb=(0.82, 0.86, 0.98),
    )

    canvas.cursor_y = PAGE_HEIGHT - 152
    body = html_to_text(data.get("body", ""))
    if body:
        canvas.add_wrapped_paragraph(body, size=10.4, max_chars=92, line_height=15.5)

    canvas.add_image(data.get("image"))

    raw_sections = str(data.get("sections_text", "")).strip()
    if raw_sections:
        for block in raw_sections.split("\n\n"):
            block = block.strip()
            if not block:
                continue
            if "::" in block:
                heading, text = block.split("::", 1)
                canvas.add_section_heading(heading.strip(), accent_rgb=accent)
                canvas.add_wrapped_paragraph(html_to_text(text.strip()) or text.strip(), size=10.0)
            else:
                canvas.add_wrapped_paragraph(block, size=10.0)

    if isinstance(data.get("sections"), list):
        for sec in data["sections"]:
            if isinstance(sec, dict):
                if sec.get("heading"):
                    canvas.add_section_heading(str(sec["heading"]), accent_rgb=accent)
                if sec.get("body"):
                    canvas.add_wrapped_paragraph(html_to_text(sec["body"]) or str(sec["body"]), size=10.0)


_RENDERERS: Dict[str, Callable[[PDFCanvas, Dict[str, Any]], None]] = {
    "invoice": _render_invoice,
    "report": _render_report,
    "certificate": _render_certificate,
    "receipt": _render_receipt,
    "resume": _render_resume,
    "proposal": _render_proposal,
    "letter": _render_letter,
    "ticket": _render_ticket,
    "payslip": _render_payslip,
    "custom": _render_custom,
}


def render_pdf(template_id: str, payload: Dict[str, Any]) -> RenderResult:
    """Render any registered template ID with payload data into PDF 1.4 bytes."""
    tpl = str(template_id).strip().lower()
    if tpl not in _RENDERERS:
        raise ValueError(f"Unsupported template '{template_id}'. Available: {', '.join(_RENDERERS)}")

    title = str(
        payload.get("title")
        or payload.get("invoice_number")
        or payload.get("full_name")
        or payload.get("event_name")
        or payload.get("receipt_id")
        or TEMPLATE_CATALOG[tpl]["name"]
    )
    canvas = PDFCanvas(title=title)
    _RENDERERS[tpl](canvas, payload)
    return canvas.build()
