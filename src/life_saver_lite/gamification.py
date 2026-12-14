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
    """XP needed to go from `level` to `level + 1`: 100, 125, 150, ..."""
    return 100 + 25 * (level - 1)


def level_from_xp(xp):
    """(level, XP already earned inside that level) for a total XP."""
    level, remaining = 1, max(0, int(xp))
    while remaining >= xp_for_next_level(level):
        remaining -= xp_for_next_level(level)
        level += 1
    return level, remaining


def rank_for_level(level):
    rank = RANKS[0][1]
    for min_level, name in RANKS:
        if level >= min_level:
            rank = name
    return rank


def status():
    """Everything the dashboard's level badge shows."""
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
    """(xp, stat, name) for a completed task, course to-do or assignment."""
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
    """Make the XP ledger match the item's completed state.

    Returns the XP change: +n when newly completed, -n when un-completed,
    0 when nothing changed. Does not commit.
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
    """Mark an item done / not done and update XP. Returns the XP change."""
    obj.completed = completed
    obj.completed_at = datetime.now() if completed else None
    return sync_award(source_type, obj)


def drop_award(source_type, source_id):
    """Remove an item's XP when the item itself is deleted."""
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
    """Each stat starts at 10 and grows by 1 for every 5 XP earned in it."""
    by_stat = dict(db.session.query(XpAward.stat, db.func.sum(XpAward.xp)).group_by(XpAward.stat).all())
    return {s: 10 + (by_stat.get(s) or 0) // 5 for s in STATS}


def radar(stats, floor=120):
    """SVG geometry for the radar: grid rings, axis labels and the stat shape."""
    cap = max(floor, int(max(stats.values()) * 1.1 + 1))

    def point(dx, dy, fraction):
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
    return XpAward.query.order_by(XpAward.earned_at.desc(), XpAward.id.desc()).limit(limit).all()
