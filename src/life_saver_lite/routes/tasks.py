"""Personal tasks: add, tick off, delete."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from life_saver_lite import db
from life_saver_lite.gamification import drop_award, set_completed
from life_saver_lite.models import PRIORITIES, Task
from life_saver_lite.routes import back_to, parse_date, parse_priority, xp_flash

tasks_bp = Blueprint("tasks", __name__)


@tasks_bp.route("/")
def index():
    """Show the task list.

    Route: ``GET /tasks/``.

    Open tasks come first, sorted by due date (tasks without one last) and
    then by priority, followed by the 20 most recently completed tasks.

    Returns:
        str: The rendered ``tasks/index.html`` page.
    """
    open_tasks = Task.query.filter_by(completed=False).all()
    # Overdue and dated tasks first (soonest first), then undated ones.
    open_tasks.sort(key=lambda t: (t.due_date is None, t.due_date or 0, PRIORITIES.index(t.priority or "medium")))
    done = Task.query.filter_by(completed=True).order_by(Task.completed_at.desc()).limit(20).all()
    return render_template("tasks/index.html", open_tasks=open_tasks, done=done, priorities=PRIORITIES)


@tasks_bp.route("/add", methods=["POST"])
def add():
    """Add a task from the submitted form.

    Route: ``POST /tasks/add``.

    Form fields: ``task`` (required), ``due_date``, ``priority``, ``notes``,
    and ``next`` (where to go afterwards, see
    :func:`~life_saver_lite.routes.back_to`). Shows a warning if ``task`` is
    empty.

    Returns:
        flask.Response: A redirect to ``next``, or to the task list.
    """
    text = (request.form.get("task") or "").strip()
    if not text:
        flash("Write what the task is.", "warning")
        return redirect(url_for("tasks.index"))
    db.session.add(
        Task(
            task=text[:500],
            due_date=parse_date(request.form.get("due_date")),
            priority=parse_priority(request.form.get("priority")),
            notes=(request.form.get("notes") or "").strip() or None,
        )
    )
    db.session.commit()
    return back_to(url_for("tasks.index"))


@tasks_bp.route("/<int:task_id>/toggle", methods=["POST"])
def toggle(task_id):
    """Mark a task as done or not done.

    Route: ``POST /tasks/<task_id>/toggle``.

    Completing a task earns XP and shows the "+N XP" pop-up. Marking it as
    not done removes the XP again.

    Args:
        task_id (int): The task's ``id``.

    Returns:
        flask.Response: A redirect to the form's ``next`` field, or to the
        task list.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such task (shown as a
            404 page).
    """
    task = db.get_or_404(Task, task_id)
    change = set_completed("task", task, not task.completed)
    db.session.commit()
    xp_flash(change, task.task)
    return back_to(url_for("tasks.index"))


@tasks_bp.route("/<int:task_id>/delete", methods=["POST"])
def delete(task_id):
    """Delete a task and its XP.

    Route: ``POST /tasks/<task_id>/delete``.

    Args:
        task_id (int): The task's ``id``.

    Returns:
        flask.Response: A redirect to the task list.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such task (shown as a
            404 page).
    """
    task = db.get_or_404(Task, task_id)
    drop_award("task", task.id)
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for("tasks.index"))
