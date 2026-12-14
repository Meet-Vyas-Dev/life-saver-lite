"""The app's pages, one blueprint per area: dashboard, tasks, courses."""

from datetime import date


def parse_date(raw):
    """'2026-11-20' -> date, or None for an empty/invalid value."""
    try:
        return date.fromisoformat((raw or "").strip())
    except ValueError:
        return None


def parse_priority(raw):
    from life_saver_lite.models import PRIORITIES

    raw = (raw or "").strip().lower()
    return raw if raw in PRIORITIES else "medium"


def xp_flash(change, label):
    """Show a '+12 XP' pop-up on the next page (see base.html)."""
    from flask import flash

    if change > 0:
        flash(f"{change}|{label}", "xp")


def back_to(default):
    """Where to go after a form: the form's `next` field if it's a page on
    this site, otherwise `default`. Never follows links to other sites."""
    from flask import redirect, request

    target = request.form.get("next") or ""
    if not target.startswith("/") or target.startswith("//") or "\\" in target:
        target = default
    return redirect(target)
