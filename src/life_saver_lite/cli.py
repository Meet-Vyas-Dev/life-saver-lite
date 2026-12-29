"""The `life-saver-lite` command: starts the app on http://127.0.0.1:5000."""

import argparse

from life_saver_lite import __version__, create_app


def main(argv=None):
    """Run the ``life-saver-lite`` command.

    Reads the command-line options, builds the app with the default
    configuration and serves it until it is stopped with Ctrl+C.

    Args:
        argv (list[str], optional): Command-line arguments without the
            program name, such as ``["--port", "8000"]``. Defaults to None,
            which reads them from ``sys.argv``.

    Raises:
        SystemExit: After ``--version`` or ``--help``, or when an option is
            invalid (raised by :mod:`argparse`).
    """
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
