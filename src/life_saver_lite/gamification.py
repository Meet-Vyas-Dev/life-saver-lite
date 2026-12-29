"""XP, levels, ranks and the life-stats radar.

Completing something earns XP once. The amount depends on what it is and its
priority; the wording decides which of five life stats it feeds:

    STR  Output         exercises, assignments, writing, code
    AGI  Coordination   admin, planning, meetings, anything else
    PER  Communication  talks, presentations, teaching
    INT  Learning       lectures, reading, studying
    VIT  Vitality       health, sport, chores
"""

import re
from datetime import datetime

from life_saver_lite import db
from life_saver_lite.models import XpAward

# ── Levels & ranks ──────────────────────────────────────────────────────────

TITLE = "Adventurer"
RANKS = [(1, "E"), (5, "D"), (10, "C"), (20, "B"), (35, "A"), (50, "S")]  # (from level, rank)


def xp_for_next_level(level):
    """Return the XP needed to go from one level to the next.

    The first level-up needs 100 XP, and each later one needs 25 more:
    100, 125, 150, ...

    Args:
        level (int): The current level, starting at 1.

    Returns:
        int: XP needed to reach ``level + 1``.

    Example:
        >>> xp_for_next_level(1)
        100
        >>> xp_for_next_level(3)
        150
    """
    return 100 + 25 * (level - 1)


def level_from_xp(xp):
    """Convert a total amount of XP into a level.

    Args:
        xp (int | float): Total XP earned so far. A float is rounded down to
            a whole number, and a negative value counts as 0.

    Returns:
        tuple[int, int]: The level (starting at 1) and the XP already earned
        towards the next level.

    Example:
        >>> level_from_xp(0)
        (1, 0)
        >>> level_from_xp(230)
        (3, 5)
    """
    level, remaining = 1, max(0, int(xp))
    while remaining >= xp_for_next_level(level):
        remaining -= xp_for_next_level(level)
        level += 1
    return level, remaining


def rank_for_level(level):
    """Return the rank letter for a level.

    Ranks start at level 1 (E), 5 (D), 10 (C), 20 (B), 35 (A) and 50 (S).

    Args:
        level (int): A level, starting at 1. Levels below 1 get rank E.

    Returns:
        str: ``"E"``, ``"D"``, ``"C"``, ``"B"``, ``"A"`` or ``"S"``.

    Example:
        >>> rank_for_level(12)
        'C'
    """
    rank = RANKS[0][1]
    for min_level, name in RANKS:
        if level >= min_level:
            rank = name
    return rank


def status():
    """Summarise the player's progress for the dashboard's level badge.

    Reads the total XP from the database, so it needs an application context.

    Returns:
        dict: With these keys:

        - ``title`` (str): Always ``"Adventurer"``.
        - ``total_xp`` (int): All XP earned.
        - ``level`` (int): Current level.
        - ``rank`` (str): Current rank letter.
        - ``xp_in_level`` (int): XP earned towards the next level.
        - ``xp_per_level`` (int): XP the current level needs in total.
        - ``percent`` (int): Progress through the current level, 0 to 100.
        - ``next_rank`` (tuple[int, str] | None): Level and letter of the
          next rank, or None at rank S.
    """
    total = db.session.query(db.func.sum(XpAward.xp)).scalar() or 0
    level, into = level_from_xp(total)
    need = xp_for_next_level(level)
    next_rank = next(((lvl, name) for lvl, name in RANKS if lvl > level), None)
    return {
        "title": TITLE,
        "total_xp": total,
        "level": level,
        "rank": rank_for_level(level),
        "xp_in_level": into,
        "xp_per_level": need,
        "percent": round(100 * into / need),
        "next_rank": next_rank,
    }


# ── Earning XP ──────────────────────────────────────────────────────────────

PRIORITY_FACTOR = {"high": 1.5, "medium": 1.0, "low": 0.75}

_HEALTH = re.compile(r"\b(gym|run|running|workout|walk|yoga|health|doctor|sleep|cook|clean|laundry|swim|stretch)\b", re.I)
_COMMS = re.compile(r"\b(present|presentation|talk|poster|seminar|teach|teaching|tutorial|outreach)\b", re.I)
_OUTPUT = re.compile(r"\b(exercise|exercises|homework|sheet|lab|write|writing|draft|code|coding|implement|report|essay|project)\b", re.I)
_LEARN = re.compile(r"\b(lecture|read|reading|learn|study|studying|revise|revision|notes|watch)\b", re.I)


def classify(source_type, obj):
    """Work out the XP, life stat and name for a completed item.

    Base XP is 15 for an assignment, 5 for a task, and 8, 5 or 4 for a course
    to-do, depending on its wording. The base is multiplied by the priority
    factor (high 1.5, medium 1, low 0.75) and rounded, with a minimum of 1. A
    missing or unknown priority counts as medium. Keywords in the text choose
    the life stat (see the module description).

    Args:
        source_type (str): ``"assignment"``, ``"course_todo"`` or ``"task"``.
        obj (Assignment | CourseTodo | Task): The item. Only its text
            (``title`` or ``task``) and ``priority`` are read.

    Returns:
        tuple[int, str, str]: The XP, the stat (``"str"``, ``"agi"``,
        ``"per"``, ``"int"`` or ``"vit"``) and the item's text.

    Raises:
        ValueError: If ``source_type`` is not one of the three kinds.
    """
    if source_type == "assignment":
        name, base, stat = obj.title, 15, "str"
    elif source_type == "course_todo":
        name = obj.task
        if _COMMS.search(name):
            base, stat = 5, "per"
        elif _OUTPUT.search(name):
            base, stat = 8, "str"
        else:
            base, stat = 4, "int"
    elif source_type == "task":
        name, base = obj.task, 5
        if _HEALTH.search(name):
            stat = "vit"
        elif _OUTPUT.search(name):
            stat = "str"
        elif _LEARN.search(name):
            stat = "int"
        elif _COMMS.search(name):
            stat = "per"
        else:
            stat = "agi"
    else:
        raise ValueError(f"unknown source type {source_type!r}")
    factor = PRIORITY_FACTOR.get((obj.priority or "medium").lower(), 1.0)
    return max(1, round(base * factor)), stat, name


def sync_award(source_type, obj):
    """Make the XP records match an item's completed state.

    Adds an :class:`~life_saver_lite.models.XpAward` if the item is completed
    and has none, or deletes its award if the item is no longer completed.
    The caller must commit the database session.

    Args:
        source_type (str): ``"assignment"``, ``"course_todo"`` or ``"task"``.
        obj (Assignment | CourseTodo | Task): The item. It must already be
            saved, so that it has an ``id``.

    Returns:
        int: The XP change: positive when XP was added, negative when it was
        removed, 0 when nothing changed.

    Raises:
        ValueError: If ``source_type`` is not one of the three kinds and an
            award has to be created.
    """
    award = XpAward.query.filter_by(source_type=source_type, source_id=obj.id).first()
    if obj.completed and award is None:
        xp, stat, name = classify(source_type, obj)
        db.session.add(XpAward(source_type=source_type, source_id=obj.id, source_name=name[:500], xp=xp, stat=stat))
        return xp
    if not obj.completed and award is not None:
        db.session.delete(award)
        return -award.xp
    return 0


def set_completed(source_type, obj, completed):
    """Mark an item as done or not done, and update its XP.

    Also sets ``completed_at`` to the current time, or clears it. The caller
    must commit the database session.

    Args:
        source_type (str): ``"assignment"``, ``"course_todo"`` or ``"task"``.
        obj (Assignment | CourseTodo | Task): The item to change.
        completed (bool): True to mark it as done, False to mark it as open
            again.

    Returns:
        int: The XP change, as returned by :func:`sync_award`.

    Raises:
        ValueError: If ``source_type`` is not one of the three kinds and an
            award has to be created.
    """
    obj.completed = completed
    obj.completed_at = datetime.now() if completed else None
    return sync_award(source_type, obj)


def drop_award(source_type, source_id):
    """Delete an item's XP award, if it has one.

    Call this when the item itself is deleted. The caller must commit the
    database session.

    Args:
        source_type (str): ``"assignment"``, ``"course_todo"`` or ``"task"``.
        source_id (int): The item's ``id``.
    """
    XpAward.query.filter_by(source_type=source_type, source_id=source_id).delete()


# ── Life stats radar ────────────────────────────────────────────────────────

STATS = ("str", "agi", "per", "int", "vit")
STAT_NAMES = {
    "str": "Output: exercises, code, writing",
    "agi": "Coordination: planning, admin",
    "per": "Communication: talks, teaching",
    "int": "Learning: lectures, reading",
    "vit": "Vitality: health, habits",
}
# Direction of each axis on the 100×100 SVG (centre 50,50), clockwise from the top.
AXES = [("str", 0, -40), ("agi", 38, -12), ("per", 23, 32), ("int", -23, 32), ("vit", -38, -12)]


def life_stats():
    """Return the five life stats.

    Each stat starts at 10 and grows by 1 for every 5 XP earned in it. Reads
    the database, so it needs an application context.

    Returns:
        dict[str, int]: Stat values, keyed by ``"str"``, ``"agi"``,
        ``"per"``, ``"int"`` and ``"vit"``.
    """
    by_stat = dict(db.session.query(XpAward.stat, db.func.sum(XpAward.xp)).group_by(XpAward.stat).all())
    return {s: 10 + (by_stat.get(s) or 0) // 5 for s in STATS}


def radar(stats, floor=120):
    """Compute the SVG geometry for the life-stats radar chart.

    Coordinates are for a 100 × 100 SVG canvas centred on (50, 50). The outer
    ring stands for ``floor``, or for a little more than the highest stat if
    that is larger.

    Args:
        stats (dict[str, int]): Stat values, as returned by
            :func:`life_stats`.
        floor (int, optional): Smallest value for the outer ring, so that a
            new player's shape doesn't fill the whole chart. Defaults to 120.

    Returns:
        dict: With these keys:

        - ``rings`` (list[str]): SVG ``points`` strings for the three grid
          rings, at one third, two thirds and all of the scale.
        - ``shape`` (str): SVG ``points`` string for the stats polygon.
        - ``labels`` (list[dict]): For each axis, its ``key``, label
          ``text``, label position (``x``, ``y``), text ``anchor``, and the
          end of the axis line (``ax``, ``ay``).

    Raises:
        KeyError: If ``stats`` is missing one of the five stats.
    """
    cap = max(floor, int(max(stats.values()) * 1.1 + 1))

    def point(dx, dy, fraction):
        """Return ``"x,y"`` for the point ``fraction`` of the way along an axis."""
        return f"{round(50 + dx * fraction, 2)},{round(50 + dy * fraction, 2)}"

    return {
        "rings": [" ".join(point(dx, dy, f) for _, dx, dy in AXES) for f in (0.33, 0.66, 1.0)],
        "shape": " ".join(point(dx, dy, max(stats[key] / cap, 0.04)) for key, dx, dy in AXES),
        "labels": [
            {
                "key": key,
                "text": key.upper(),
                "x": round(50 + dx * 1.24, 2),
                "y": round(50 + dy * 1.2 + 1.8, 2),
                "anchor": "middle" if abs(dx) < 5 else ("start" if dx > 0 else "end"),
                "ax": 50 + dx,
                "ay": 50 + dy,
            }
            for key, dx, dy in AXES
        ],
    }


def recent_awards(limit=6):
    """Return the most recently earned XP awards, newest first.

    Args:
        limit (int, optional): Largest number of awards to return.
            Defaults to 6.

    Returns:
        list[XpAward]: The awards.
    """
    return XpAward.query.order_by(XpAward.earned_at.desc(), XpAward.id.desc()).limit(limit).all()
