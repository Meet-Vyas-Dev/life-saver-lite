"""Courses with their assignments, exams and to-dos."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from life_saver_lite import db
from life_saver_lite.gamification import drop_award, set_completed
from life_saver_lite.models import PRIORITIES, Assignment, Course, CourseTodo, Exam
from life_saver_lite.routes import back_to, parse_date, parse_priority, xp_flash

courses_bp = Blueprint("courses", __name__)


def _back(course_id):
    """Return a redirect to a course's page.

    Args:
        course_id (int): The course's ``id``.

    Returns:
        flask.Response: A redirect to ``/courses/<course_id>``.
    """
    return redirect(url_for("courses.detail", course_id=course_id))


# ── Courses ─────────────────────────────────────────────────────────────────


@courses_bp.route("/")
def index():
    """Show all courses in alphabetical order.

    Route: ``GET /courses/``.

    Returns:
        str: The rendered ``courses/index.html`` page.
    """
    courses = Course.query.order_by(Course.name).all()
    return render_template("courses/index.html", courses=courses)


def _fill_course(course, form):
    """Copy the course form's fields onto a course, without saving it.

    Spaces around values are removed and long values are cut to the column
    length. An empty code or semester becomes None, and a missing colour
    becomes ``"#4A90D9"``.

    Args:
        course (Course): The course to change.
        form (werkzeug.datastructures.MultiDict): The submitted form, with
            ``name``, ``code``, ``semester`` and ``color``.
    """
    course.name = (form.get("name") or "").strip()[:200]
    course.code = (form.get("code") or "").strip()[:50] or None
    course.semester = (form.get("semester") or "").strip()[:50] or None
    course.color = (form.get("color") or "#4A90D9")[:7]


@courses_bp.route("/add", methods=["GET", "POST"])
def add():
    """Add a course.

    Route: ``GET`` and ``POST /courses/add``.

    ``GET`` shows an empty course form. ``POST`` saves the course if it has a
    name, otherwise shows the form again with a warning.

    Returns:
        str | flask.Response: The rendered ``courses/form.html`` page, or a
        redirect to the new course's page.
    """
    course = Course()
    if request.method == "POST":
        _fill_course(course, request.form)
        if course.name:
            db.session.add(course)
            db.session.commit()
            flash(f"Course “{course.name}” added.", "success")
            return _back(course.id)
        flash("Give the course a name.", "warning")
    return render_template("courses/form.html", course=course, editing=False)


@courses_bp.route("/<int:course_id>")
def detail(course_id):
    """Show one course with its to-dos, assignments and exams.

    Route: ``GET /courses/<course_id>``.

    Args:
        course_id (int): The course's ``id``.

    Returns:
        str: The rendered ``courses/detail.html`` page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such course (shown as a
            404 page).
    """
    course = db.get_or_404(Course, course_id)
    return render_template("courses/detail.html", course=course, priorities=PRIORITIES)


@courses_bp.route("/<int:course_id>/edit", methods=["GET", "POST"])
def edit(course_id):
    """Edit a course.

    Route: ``GET`` and ``POST /courses/<course_id>/edit``.

    ``GET`` shows the course form filled in. ``POST`` saves the changes if the
    course still has a name, otherwise discards them and shows the form again
    with a warning.

    Args:
        course_id (int): The course's ``id``.

    Returns:
        str | flask.Response: The rendered ``courses/form.html`` page, or a
        redirect to the course's page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such course (shown as a
            404 page).
    """
    course = db.get_or_404(Course, course_id)
    if request.method == "POST":
        _fill_course(course, request.form)
        if course.name:
            db.session.commit()
            return _back(course.id)
        db.session.rollback()
        flash("Give the course a name.", "warning")
    return render_template("courses/form.html", course=course, editing=True)


@courses_bp.route("/<int:course_id>/delete", methods=["POST"])
def delete(course_id):
    """Delete a course.

    Route: ``POST /courses/<course_id>/delete``.

    Also deletes its to-dos, assignments and exams, and the XP earned for
    them.

    Args:
        course_id (int): The course's ``id``.

    Returns:
        flask.Response: A redirect to the course list.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such course (shown as a
            404 page).
    """
    course = db.get_or_404(Course, course_id)
    for todo in course.todos:
        drop_award("course_todo", todo.id)
    for assignment in course.assignments:
        drop_award("assignment", assignment.id)
    db.session.delete(course)
    db.session.commit()
    flash(f"Deleted “{course.name}”.", "info")
    return redirect(url_for("courses.index"))


# ── Course to-dos ───────────────────────────────────────────────────────────


@courses_bp.route("/<int:course_id>/todos/add", methods=["POST"])
def add_todo(course_id):
    """Add a to-do to a course.

    Route: ``POST /courses/<course_id>/todos/add``.

    Form fields: ``task`` (required), ``due_date`` and ``priority``. Nothing
    is added if ``task`` is empty.

    Args:
        course_id (int): The course's ``id``.

    Returns:
        flask.Response: A redirect to the course's page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such course (shown as a
            404 page).
    """
    course = db.get_or_404(Course, course_id)
    text = (request.form.get("task") or "").strip()
    if text:
        db.session.add(
            CourseTodo(
                course_id=course.id,
                task=text[:500],
                due_date=parse_date(request.form.get("due_date")),
                priority=parse_priority(request.form.get("priority")),
            )
        )
        db.session.commit()
    return _back(course.id)


@courses_bp.route("/todos/<int:todo_id>/toggle", methods=["POST"])
def toggle_todo(todo_id):
    """Mark a course to-do as done or not done.

    Route: ``POST /courses/todos/<todo_id>/toggle``.

    Completing it earns XP and shows the "+N XP" pop-up. Marking it as not
    done removes the XP again.

    Args:
        todo_id (int): The to-do's ``id``.

    Returns:
        flask.Response: A redirect to the form's ``next`` field, or to the
        course's page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such to-do (shown as a
            404 page).
    """
    todo = db.get_or_404(CourseTodo, todo_id)
    change = set_completed("course_todo", todo, not todo.completed)
    db.session.commit()
    xp_flash(change, todo.task)
    return back_to(url_for("courses.detail", course_id=todo.course_id))


@courses_bp.route("/todos/<int:todo_id>/delete", methods=["POST"])
def delete_todo(todo_id):
    """Delete a course to-do and its XP.

    Route: ``POST /courses/todos/<todo_id>/delete``.

    Args:
        todo_id (int): The to-do's ``id``.

    Returns:
        flask.Response: A redirect to the course's page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such to-do (shown as a
            404 page).
    """
    todo = db.get_or_404(CourseTodo, todo_id)
    drop_award("course_todo", todo.id)
    db.session.delete(todo)
    db.session.commit()
    return _back(todo.course_id)


# ── Assignments ─────────────────────────────────────────────────────────────


@courses_bp.route("/<int:course_id>/assignments/add", methods=["POST"])
def add_assignment(course_id):
    """Add an assignment to a course.

    Route: ``POST /courses/<course_id>/assignments/add``.

    Form fields: ``title`` (required), ``due_date`` and ``priority``. Nothing
    is added if ``title`` is empty.

    Args:
        course_id (int): The course's ``id``.

    Returns:
        flask.Response: A redirect to the course's page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such course (shown as a
            404 page).
    """
    course = db.get_or_404(Course, course_id)
    title = (request.form.get("title") or "").strip()
    if title:
        db.session.add(
            Assignment(
                course_id=course.id,
                title=title[:300],
                due_date=parse_date(request.form.get("due_date")),
                priority=parse_priority(request.form.get("priority")),
            )
        )
        db.session.commit()
    return _back(course.id)


@courses_bp.route("/assignments/<int:assignment_id>/toggle", methods=["POST"])
def toggle_assignment(assignment_id):
    """Mark an assignment as done or not done.

    Route: ``POST /courses/assignments/<assignment_id>/toggle``.

    Completing it earns XP and shows the "+N XP" pop-up. Marking it as not
    done removes the XP again.

    Args:
        assignment_id (int): The assignment's ``id``.

    Returns:
        flask.Response: A redirect to the form's ``next`` field, or to the
        course's page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such assignment (shown as a
            404 page).
    """
    assignment = db.get_or_404(Assignment, assignment_id)
    change = set_completed("assignment", assignment, not assignment.completed)
    db.session.commit()
    xp_flash(change, assignment.title)
    return back_to(url_for("courses.detail", course_id=assignment.course_id))


@courses_bp.route("/assignments/<int:assignment_id>/delete", methods=["POST"])
def delete_assignment(assignment_id):
    """Delete an assignment and its XP.

    Route: ``POST /courses/assignments/<assignment_id>/delete``.

    Args:
        assignment_id (int): The assignment's ``id``.

    Returns:
        flask.Response: A redirect to the course's page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such assignment (shown as a
            404 page).
    """
    assignment = db.get_or_404(Assignment, assignment_id)
    drop_award("assignment", assignment.id)
    db.session.delete(assignment)
    db.session.commit()
    return _back(assignment.course_id)


# ── Exams ───────────────────────────────────────────────────────────────────


@courses_bp.route("/<int:course_id>/exams/add", methods=["POST"])
def add_exam(course_id):
    """Add an exam to a course.

    Route: ``POST /courses/<course_id>/exams/add``.

    Form fields: ``title`` (required), ``exam_date`` and ``location``.
    Nothing is added if ``title`` is empty.

    Args:
        course_id (int): The course's ``id``.

    Returns:
        flask.Response: A redirect to the course's page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such course (shown as a
            404 page).
    """
    course = db.get_or_404(Course, course_id)
    title = (request.form.get("title") or "").strip()
    if title:
        db.session.add(
            Exam(
                course_id=course.id,
                title=title[:300],
                exam_date=parse_date(request.form.get("exam_date")),
                location=(request.form.get("location") or "").strip()[:200] or None,
            )
        )
        db.session.commit()
    return _back(course.id)


@courses_bp.route("/exams/<int:exam_id>/delete", methods=["POST"])
def delete_exam(exam_id):
    """Delete an exam.

    Route: ``POST /courses/exams/<exam_id>/delete``.

    Args:
        exam_id (int): The exam's ``id``.

    Returns:
        flask.Response: A redirect to the course's page.

    Raises:
        werkzeug.exceptions.NotFound: If there is no such exam (shown as a
            404 page).
    """
    exam = db.get_or_404(Exam, exam_id)
    db.session.delete(exam)
    db.session.commit()
    return _back(exam.course_id)
