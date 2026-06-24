import argparse

from app.webapp import run_webapp


def main():
    parser = argparse.ArgumentParser(description="Dashboard interactivo del modelo.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8050)
    parser.add_argument("--open", action="store_true", help="Abrir navegador automaticamente")
    args = parser.parse_args()

    run_webapp(host=args.host, port=args.port, open_browser=args.open)


if __name__ == "__main__":
    main()
