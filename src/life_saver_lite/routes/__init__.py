"""The app's pages, one blueprint per area: dashboard, tasks, courses."""

from datetime import date


def parse_date(raw):
    """Read a date from a form field.

    Args:
        raw (str | None): Date in ISO format, such as ``"2026-11-20"``.
            Spaces around it are ignored.

    Returns:
        datetime.date | None: The date, or None if ``raw`` is empty, missing
        or not a valid date.

    Example:
        >>> parse_date("2026-11-20")
        datetime.date(2026, 11, 20)
        >>> parse_date("tomorrow") is None
        True
    """
    try:
        return date.fromisoformat((raw or "").strip())
    except ValueError:
        return None


def parse_priority(raw):
    """Read a priority from a form field.

    Args:
        raw (str | None): The submitted value. Upper or lower case and spaces
            around it are ignored.

    Returns:
        str: ``"high"``, ``"medium"`` or ``"low"``. Any other value gives
        ``"medium"``.

    Example:
        >>> parse_priority(" HIGH ")
        'high'
        >>> parse_priority("urgent")
        'medium'
    """
    from life_saver_lite.models import PRIORITIES

    raw = (raw or "").strip().lower()
    return raw if raw in PRIORITIES else "medium"


def xp_flash(change, label):
    """Queue a "+N XP" pop-up for the next page.

    The message is stored as ``"<change>|<label>"`` in the ``"xp"`` message
    category, and ``base.html`` passes it to the theme's pop-up. Nothing is
    shown unless ``change`` is positive. Needs a request context.

    Args:
        change (int): XP change, as returned by
            :func:`~life_saver_lite.gamification.set_completed`.
        label (str): Name of the completed item, shown in the pop-up.
    """
    from flask import flash

    if change > 0:
        flash(f"{change}|{label}", "xp")


def back_to(default):
    """Redirect after a form back to the page the user came from.

    Uses the form's ``next`` field if it is a path on this site: it starts
    with a single ``/`` and contains no backslash. Anything else, including
    links to other sites, is replaced by ``default``. This prevents open
    redirects. Needs a request context.

    Args:
        default (str): URL to use when ``next`` is missing or not safe.

    Returns:
        flask.Response: A redirect response.
    """
    from flask import redirect, request

    target = request.form.get("next") or ""
    if not target.startswith("/") or target.startswith("//") or "\\" in target:
        target = default
    return redirect(target)
