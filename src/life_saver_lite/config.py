"""Settings for Life Saver Lite.

Your data lives in one SQLite file. By default that's ``~/.life_saver_lite/``;
set the ``LIFE_SAVER_LITE_DATA_DIR`` environment variable to keep it somewhere
else (for example ``./instance`` while developing).
"""

import os
import secrets
from pathlib import Path


def data_dir():
    """Folder for the database and the secret key."""
    configured = os.environ.get("LIFE_SAVER_LITE_DATA_DIR", "").strip()
    folder = Path(configured).expanduser() if configured else Path.home() / ".life_saver_lite"
    folder = folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def secret_key(folder):
    """A random key that signs the session cookie (used for flash messages).

    It's created once and saved next to the database, so it survives restarts.
    """
    key_file = folder / "secret_key"
    if key_file.is_file():
        return key_file.read_text(encoding="utf-8").strip()
    key = secrets.token_hex(32)
    key_file.write_text(key, encoding="utf-8")
    return key


def default_config():
    folder = data_dir()
    return {
        "SECRET_KEY": os.environ.get("SECRET_KEY") or secret_key(folder),
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + (folder / "life_saver_lite.db").as_posix(),
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
    }
