"""Settings for Life Saver Lite.

Your data lives in one SQLite file. By default that's ``~/.life_saver_lite/``;
set the ``LIFE_SAVER_LITE_DATA_DIR`` environment variable to keep it somewhere
else (for example ``./instance`` while developing).
"""

import os
import secrets
from pathlib import Path


def data_dir():
    """Return the folder that holds the database and the secret key.

    The folder is the ``LIFE_SAVER_LITE_DATA_DIR`` environment variable if it
    is set (``~`` is expanded), otherwise ``~/.life_saver_lite``. It is
    created if it does not exist.

    Returns:
        pathlib.Path: Absolute path of the folder.
    """
    configured = os.environ.get("LIFE_SAVER_LITE_DATA_DIR", "").strip()
    folder = Path(configured).expanduser() if configured else Path.home() / ".life_saver_lite"
    folder = folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def secret_key(folder):
    """Return the secret key that signs the session cookie.

    Flask needs the key to show messages such as "Course added". It is
    created once as 64 random hexadecimal characters and saved in the file
    ``secret_key`` inside ``folder``, so it stays the same after a restart.

    Args:
        folder (pathlib.Path): Folder to read the key from, or to save a new
            key in. Usually :func:`data_dir`.

    Returns:
        str: The key.
    """
    key_file = folder / "secret_key"
    if key_file.is_file():
        return key_file.read_text(encoding="utf-8").strip()
    key = secrets.token_hex(32)
    key_file.write_text(key, encoding="utf-8")
    return key


def default_config():
    """Return the settings used when the app runs normally.

    If the ``SECRET_KEY`` environment variable is set, it replaces the saved
    key from :func:`secret_key`.

    Returns:
        dict: Flask settings: ``SECRET_KEY``, ``SQLALCHEMY_DATABASE_URI`` (the
        SQLite file ``life_saver_lite.db`` in :func:`data_dir`) and
        ``SQLALCHEMY_TRACK_MODIFICATIONS``.
    """
    folder = data_dir()
    return {
        "SECRET_KEY": os.environ.get("SECRET_KEY") or secret_key(folder),
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + (folder / "life_saver_lite.db").as_posix(),
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
    }
