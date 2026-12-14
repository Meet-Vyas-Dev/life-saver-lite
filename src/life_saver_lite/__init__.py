"""Life Saver Lite: a small planner for courses and tasks that earns XP."""

from pathlib import Path

from flask import Flask, abort, send_from_directory
from flask_sqlalchemy import SQLAlchemy

__version__ = "0.1.0"

db = SQLAlchemy()

VENDOR_DIR = Path(__file__).parent / "vendor" / "bootstrap-5.3.8-dist"


def create_app(test_config=None):
    """Build the Flask app. `test_config` overrides settings (used by tests)."""
    from life_saver_lite.config import default_config

    app = Flask(__name__)
    if test_config is None:
        app.config.update(default_config())
    else:
        app.config.update({"SQLALCHEMY_TRACK_MODIFICATIONS": False, **test_config})

    @app.route("/bootstrap-5.3.8-dist/<path:filename>")
    def bootstrap_vendor(filename):
        """Serve Bootstrap and the theme (only the css/ and js/ folders)."""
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
        return {"app_version": __version__}

    with app.app_context():
        from life_saver_lite import models  # noqa: F401  (registers the tables)

        db.create_all()

    return app
