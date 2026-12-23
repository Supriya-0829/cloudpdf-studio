from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_FILE = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def test_overview_button_opens_pdf_studio_and_generates_download() -> None:
    app = AppTest.from_file(str(APP_FILE)).run()
    assert not app.exception

    app.button[0].click().run()
    assert not app.exception
    assert app.sidebar.radio[0].value == "PDF Studio"

    generate_button = next(button for button in app.button if button.label == "Generate PDF")
    generate_button.click().run()

    assert not app.exception
    assert any("PDF ready" in message.value for message in app.success)
    assert len(app.get("download_button")) == 1


def test_custom_template_generates_without_optional_image() -> None:
    app = AppTest.from_file(str(APP_FILE)).run()
    app.sidebar.radio[0].set_value("PDF Studio").run()
    app.selectbox[0].set_value("custom").run()
    assert not app.exception

    generate_button = next(button for button in app.button if button.label == "Generate PDF")
    generate_button.click().run()

    assert not app.exception
    assert any("PDF ready" in message.value for message in app.success)
