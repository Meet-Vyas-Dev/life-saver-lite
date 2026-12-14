"""The `life-saver-lite` command: starts the app on http://127.0.0.1:5000."""

import argparse

from life_saver_lite import __version__, create_app


def main(argv=None):
    parser = argparse.ArgumentParser(prog="life-saver-lite", description="Run Life Saver Lite.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--debug", action="store_true", help="auto-reload and show errors (development only)")
    parser.add_argument("--version", action="version", version=f"life-saver-lite {__version__}")
    args = parser.parse_args(argv)

    app = create_app()
    print(f"Life Saver Lite {__version__}: open http://{args.host}:{args.port}  (Ctrl+C to stop)")
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
