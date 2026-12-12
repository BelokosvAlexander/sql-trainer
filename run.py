import argparse

from app import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description="Локальный SQL-тренажёр")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7100)
    args = parser.parse_args()
    create_app().run(
        host=args.host,
        port=args.port,
        debug=False,
        use_reloader=False,
    )


if __name__ == "__main__":
    main()
