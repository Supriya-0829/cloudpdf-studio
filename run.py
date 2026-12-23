"""Single-command runnable entrypoint for CloudPDF Studio."""

from backend.app import create_app
from backend.config import Settings


def main() -> None:
    settings = Settings()
    app = create_app(settings=settings, start_workers=True, seed_data=True)
    print(f"\n  {settings.app_name} is running!")
    print(f"  Website:      http://{settings.host}:{settings.port}/")
    print(f"  Login Page:   http://{settings.host}:{settings.port}/login")
    print(f"  Dashboards:   http://{settings.host}:{settings.port}/app")
    print("  Demo Admin:   admin@cloudpdf.io / admin123")
    print("  Demo User:    supriya@cloudpdf.io / demo123\n")
    app.run(host=settings.host, port=settings.port, debug=settings.debug, threaded=True, use_reloader=False)


if __name__ == "__main__":
    main()
