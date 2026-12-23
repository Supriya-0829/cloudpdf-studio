"""Streamlit website for CloudPDF Studio."""

import streamlit as st


st.set_page_config(
    page_title="CloudPDF Studio",
    page_icon=":cloud:",
    layout="wide",
)

st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(135deg, #eff6ff 0%, #ffffff 55%, #eef2ff 100%);
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        [data-testid="stMainBlockContainer"] {
            max-width: 1160px;
            padding-top: 3rem;
            padding-bottom: 3rem;
        }
        .hero {
            text-align: center;
            padding: 3rem 1rem 2.5rem;
        }
        .hero h1 {
            color: #0f172a;
            font-size: clamp(2.4rem, 5vw, 4.2rem);
            line-height: 1.05;
            letter-spacing: -0.04em;
            margin-bottom: 1.25rem;
        }
        .hero p {
            max-width: 760px;
            margin: 0 auto;
            color: #64748b;
            font-size: 1.15rem;
        }
        .pill {
            display: inline-block;
            margin-bottom: 1.25rem;
            padding: 0.45rem 1rem;
            border: 1px solid #bfdbfe;
            border-radius: 999px;
            background: #eff6ff;
            color: #2563eb;
            font-weight: 700;
        }
        .stat {
            text-align: center;
            padding: 1.25rem;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            background: rgba(255, 255, 255, 0.9);
        }
        .stat strong {
            display: block;
            color: #0f172a;
            font-size: 1.75rem;
        }
        .stat span {
            color: #64748b;
            font-size: 0.9rem;
        }
        .feature-card {
            min-height: 210px;
            padding: 1.5rem;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            background: #ffffff;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.05);
        }
        .feature-card h3 {
            margin: 0.75rem 0 0.5rem;
            color: #0f172a;
        }
        .feature-card p {
            color: #64748b;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
        <div class="pill">Cloud-Native PDF Generation as a Service</div>
        <h1>Generate Stunning PDFs in the Cloud with 10 Ready-Made Templates</h1>
        <p>A complete multi-dashboard platform with authentication, live template editing,
        asynchronous worker queues, cloud object storage, and real-time analytics.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

cta_left, cta_right = st.columns([1, 1])
with cta_left:
    st.link_button("Launch Free Workspace", "#features", use_container_width=True)
with cta_right:
    st.link_button("View Platform Features", "#features", use_container_width=True)

st.markdown("<br>", unsafe_allow_html=True)
stat_columns = st.columns(4)
stats = [
    ("10", "Built-In PDF Templates"),
    ("6", "Interactive Dashboards"),
    ("< 25ms", "Avg Vector Render"),
    ("99.9%", "Queue Reliability"),
]
for column, (value, label) in zip(stat_columns, stats):
    with column:
        st.markdown(
            f'<div class="stat"><strong>{value}</strong><span>{label}</span></div>',
            unsafe_allow_html=True,
        )

st.markdown('<div id="features"></div>', unsafe_allow_html=True)
st.markdown("## Everything You Need in One Clean Platform")
st.caption("Designed like a production SaaS application with clear frontend and backend separation.")

features = [
    ("🔐", "User Login & API Keys",
     "Sign-up and sign-in with password hashing, role-based access, and regenerable API keys."),
    ("📊", "Six Dedicated Dashboards",
     "Overview, Template Studio, Job Queue, Cloud Storage, Analytics, and Admin Cloud Ops."),
    ("⚡", "Sync & Async Cloud Queue",
     "Generate PDFs instantly or dispatch background jobs with retries and Dead-Letter Queue support."),
    ("☁️", "Object Storage & Signed URLs",
     "Every artifact gets a SHA-256 ETag and time-limited presigned download link."),
]

for row_start in range(0, len(features), 2):
    columns = st.columns(2)
    for column, (icon, title, description) in zip(columns, features[row_start:row_start + 2]):
        with column:
            st.markdown(
                f"""
                <div class="feature-card">
                    <div>{icon}</div>
                    <h3>{title}</h3>
                    <p>{description}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

st.markdown("## 10 Professionally Designed PDF Templates")
templates = [
    ("Invoice", "Billing"),
    ("Executive Report", "Analytics"),
    ("Achievement Certificate", "Education"),
    ("Payment Receipt", "Billing"),
    ("Modern Resume", "HR & Career"),
    ("Project Proposal", "Business"),
    ("Business Letter", "Business"),
    ("Event Ticket", "Events"),
    ("Salary Slip", "HR & Career"),
    ("Custom Document", "General"),
]
template_columns = st.columns(5)
for index, (name, category) in enumerate(templates):
    with template_columns[index % 5]:
        st.container(border=True).markdown(f"**{name}**\n\n`{category}`")

st.divider()
st.caption("CloudPDF Studio — Cloud-Based PDF Generation System")
