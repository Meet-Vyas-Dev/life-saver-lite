"""The dashboard: level and rank, life-stats radar, what's due."""

from datetime import date, timedelta

from flask import Blueprint, render_template

from life_saver_lite import gamification
from life_saver_lite.models import Assignment, Course, CourseTodo, Exam, Task

dashboard_bp = Blueprint("dashboard", __name__)

SOON_DAYS = 14


@dashboard_bp.route("/")
def index():
    """Show the dashboard.

    Route: ``GET /``.

    Shows the level badge, the life-stats radar, recent XP, open tasks and
    course to-dos that are due today or overdue, and assignments and exams
    in the next ``SOON_DAYS`` days.

    Returns:
        str: The rendered ``dashboard.html`` page.
    """
    today = date.today()
    soon = today + timedelta(days=SOON_DAYS)

    # Today: open tasks and course to-dos that are due today or overdue.
    today_tasks = Task.query.filter(Task.completed.is_(False), Task.due_date <= today).order_by(Task.due_date).all()
    today_todos = (
        CourseTodo.query.filter(CourseTodo.completed.is_(False), CourseTodo.due_date <= today)
        .order_by(CourseTodo.due_date)
        .all()
    )

    # Coming up in the next two weeks.
    assignments = (
        Assignment.query.filter(
            Assignment.completed.is_(False), Assignment.due_date >= today, Assignment.due_date <= soon
        )
        .order_by(Assignment.due_date)
        .all()
    )
    exams = Exam.query.filter(Exam.exam_date >= today, Exam.exam_date <= soon).order_by(Exam.exam_date).all()
    upcoming = sorted(
        [{"when": a.due_date, "kind": "Assignment", "title": a.title, "course": a.course} for a in assignments]
        + [{"when": e.exam_date, "kind": "Exam", "title": e.title, "course": e.course} for e in exams],
        key=lambda item: item["when"],
    )

    stats = gamification.life_stats()
    return render_template(
        "dashboard.html",
        today=today,
        status=gamification.status(),
        stats=stats,
        stat_names=gamification.STAT_NAMES,
        radar=gamification.radar(stats),
        recent=gamification.recent_awards(),
        today_tasks=today_tasks,
        today_todos=today_todos,
        upcoming=upcoming,
        soon_days=SOON_DAYS,
        open_task_count=Task.query.filter_by(completed=False).count(),
        course_count=Course.query.count(),
    )
