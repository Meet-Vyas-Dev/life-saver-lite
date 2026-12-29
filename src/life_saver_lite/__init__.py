"""Life Saver Lite: a small planner for courses and tasks that earns XP.

The main entry point is :func:`create_app`, which builds the Flask
application. Most people start the app with the ``life-saver-lite``
command instead (see :mod:`life_saver_lite.cli`).
"""

from pathlib import Path

from flask import Flask, abort, send_from_directory
from flask_sqlalchemy import SQLAlchemy

__version__ = "0.1.0"

#: The shared database object. :func:`create_app` connects it to a database.
db = SQLAlchemy()

VENDOR_DIR = Path(__file__).parent / "vendor" / "bootstrap-5.3.8-dist"


def create_app(test_config=None):
    """Create and configure the Life Saver Lite application.

    Loads the settings, connects the database, registers the dashboard, tasks
    and courses pages, and creates any missing database tables.

    Args:
        test_config (dict, optional): Settings to use instead of the default
            configuration, for example ``{"SQLALCHEMY_DATABASE_URI":
            "sqlite:///test.db", "SECRET_KEY": "test"}``. It must contain
            ``SQLALCHEMY_DATABASE_URI``, and should contain ``SECRET_KEY`` so
            that messages can be shown. Defaults to None, which uses
            :func:`life_saver_lite.config.default_config`: the database in the
            user's data folder (created if needed).

    Returns:
        flask.Flask: The configured application, ready to run or to test.
    """
    from life_saver_lite.config import default_config

    app = Flask(__name__)
    if test_config is None:
        app.config.update(default_config())
    else:
        app.config.update({"SQLALCHEMY_TRACK_MODIFICATIONS": False, **test_config})

    @app.route("/bootstrap-5.3.8-dist/<path:filename>")
    def bootstrap_vendor(filename):
        """Serve a bundled Bootstrap or theme file.

        Only files in the ``css/`` and ``js/`` folders are served.

        Args:
            filename (str): Path inside the vendor folder, such as
                ``css/bootstrap.min.css``.

        Returns:
            flask.Response: The file.

        Raises:
            werkzeug.exceptions.NotFound: If the path is outside ``css/`` and
                ``js/``, or the file does not exist.
        """
        if not filename.startswith(("css/", "js/")):
            abort(404)
        return send_from_directory(VENDOR_DIR, filename)

    db.init_app(app)

    from life_saver_lite.routes.courses import courses_bp
    from life_saver_lite.routes.dashboard import dashboard_bp
    from life_saver_lite.routes.tasks import tasks_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(tasks_bp, url_prefix="/tasks")
    app.register_blueprint(courses_bp, url_prefix="/courses")

    @app.context_processor
    def inject_version():
        """Make ``app_version`` available in every template.

        Returns:
            dict: ``{"app_version": __version__}``.
        """
        return {"app_version": __version__}

    with app.app_context():
        from life_saver_lite import models  # noqa: F401  (registers the tables)

        db.create_all()

    return app
