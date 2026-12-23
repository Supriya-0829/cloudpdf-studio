"""Interactive Streamlit PDF generator for CloudPDF Studio."""

import base64
from typing import Any

import streamlit as st

from backend.pdf_engine import TEMPLATE_CATALOG, render_pdf

MAX_IMAGE_BYTES = 5 * 1024 * 1024
PAGES = ("Overview", "PDF Studio")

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
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        .hero {
            text-align: center;
            padding: 2rem 1rem;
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
            min-height: 185px;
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


def _open_pdf_studio() -> None:
    st.session_state["active_page"] = "PDF Studio"


def _open_overview() -> None:
    st.session_state["active_page"] = "Overview"


def _render_field(field: dict[str, Any], template_id: str) -> Any:
    key = field["key"]
    label = field["label"]
    widget_type = field["type"]
    default = TEMPLATE_CATALOG[template_id]["sample_payload"].get(key)
    widget_key = f"{template_id}_{key}"

    if widget_type == "textarea":
        value = "" if default is None else str(default)
        return st.text_area(label, value=value, key=widget_key, height=120)
    if widget_type == "number":
        value = float(default) if default is not None else 0.0
        return st.number_input(label, value=value, step=0.01, key=widget_key)
    if widget_type == "select":
        options = field["options"]
        index = options.index(default) if default in options else 0
        return st.selectbox(label, options=options, index=index, key=widget_key)
    if widget_type == "color":
        value = str(default) if default is not None else "#4f46e5"
        return st.color_picker(label, value=value, key=widget_key)
    if widget_type == "image":
        return st.file_uploader(
            label,
            type=["png", "jpg", "jpeg"],
            help="Optional PNG or JPG image, up to 5 MB.",
            key=widget_key,
        )

    value = "" if default is None else str(default)
    return st.text_input(label, value=value, key=widget_key)


def _render_overview() -> None:
    st.markdown(
        """
        <div class="hero">
            <div class="pill">CloudPDF Studio · PDF generation</div>
            <h1>Turn your details into a polished PDF</h1>
            <p>Choose a template, edit its fields, and download a ready-to-share PDF.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.button("Create a PDF", type="primary", on_click=_open_pdf_studio)

    stat_columns = st.columns(3)
    stats = [
        (str(len(TEMPLATE_CATALOG)), "Ready-made templates"),
        (str(len({item["category"] for item in TEMPLATE_CATALOG.values()})), "Template categories"),
        ("PDF 1.4", "Download format"),
    ]
    for column, (value, label) in zip(stat_columns, stats):
        with column:
            st.markdown(
                f'<div class="stat"><strong>{value}</strong><span>{label}</span></div>',
                unsafe_allow_html=True,
            )

    st.subheader("Create and download")
    features = [
        ("✏️", "Edit your document", "Start with sample content, then customize each template field."),
        ("⚡", "Generate instantly", "Render PDFs with the built-in vector document engine."),
        ("⬇️", "Download your file", "Generate a PDF and save it directly to your device."),
    ]
    columns = st.columns(3)
    for column, (icon, title, description) in zip(columns, features):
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

    st.subheader("Available templates")
    template_columns = st.columns(5)
    for index, template in enumerate(TEMPLATE_CATALOG.values()):
        with template_columns[index % len(template_columns)]:
            st.container(border=True).markdown(
                f'**{template["name"]}**\n\n`{template["category"]}`'
            )

    st.button("Open PDF Studio", on_click=_open_pdf_studio, key="open_pdf_studio")


def _render_pdf_studio() -> None:
    st.title("PDF Studio")
    st.caption("Choose a template, customize its fields, then generate and download your PDF.")

    template_ids = list(TEMPLATE_CATALOG)
    template_id = st.selectbox(
        "Document template",
        options=template_ids,
        format_func=lambda item: TEMPLATE_CATALOG[item]["name"],
        key="selected_template",
    )
    template = TEMPLATE_CATALOG[template_id]
    st.caption(f'{template["category"]} · {template["description"]}')

    payload: dict[str, Any] = {}
    with st.form(f"pdf_form_{template_id}"):
        for field in template["fields"]:
            payload[field["key"]] = _render_field(field, template_id)
        submitted = st.form_submit_button("Generate PDF", type="primary")

    if submitted:
        st.session_state.pop("generated_pdf", None)
        oversized_image = False
        for field in template["fields"]:
            if field["type"] != "image":
                continue
            uploaded_image = payload[field["key"]]
            if uploaded_image is None:
                payload[field["key"]] = ""
                continue
            image_bytes = uploaded_image.getvalue()
            if len(image_bytes) > MAX_IMAGE_BYTES:
                st.error("The image is too large. Choose a PNG or JPG smaller than 5 MB.")
                oversized_image = True
                break
            mime_type = uploaded_image.type or "image/jpeg"
            encoded_image = base64.b64encode(image_bytes).decode("ascii")
            payload[field["key"]] = f"data:{mime_type};base64,{encoded_image}"

        if not oversized_image:
            try:
                result = render_pdf(template_id, payload)
            except (TypeError, ValueError) as exc:
                st.error(f"PDF generation failed: {exc}")
            else:
                st.session_state["generated_pdf"] = {
                    "template_id": template_id,
                    "bytes": result.pdf_bytes,
                    "page_count": result.page_count,
                }

    generated_pdf = st.session_state.get("generated_pdf")
    if generated_pdf and generated_pdf["template_id"] == template_id:
        st.success(
            f'PDF ready · {generated_pdf["page_count"]} page(s) · '
            f'{len(generated_pdf["bytes"]) / 1024:.1f} KB'
        )
        st.download_button(
            "Download PDF",
            data=generated_pdf["bytes"],
            file_name=f"cloudpdf_{template_id}.pdf",
            mime="application/pdf",
            key=f"download_{template_id}",
        )

    st.button("Back to overview", on_click=_open_overview, key="back_to_overview")


st.session_state.setdefault("active_page", "Overview")
st.sidebar.title("CloudPDF Studio")
st.sidebar.radio("Workspace", options=PAGES, key="active_page")
st.sidebar.caption("Create and download a PDF using the built-in templates.")

if st.session_state["active_page"] == "PDF Studio":
    _render_pdf_studio()
else:
    _render_overview()

st.divider()
st.caption("CloudPDF Studio · PDF generation powered by the built-in vector renderer.")
