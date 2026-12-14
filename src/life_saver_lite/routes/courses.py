"""Courses with their assignments, exams and to-dos."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from life_saver_lite import db
from life_saver_lite.gamification import drop_award, set_completed
from life_saver_lite.models import PRIORITIES, Assignment, Course, CourseTodo, Exam
from life_saver_lite.routes import back_to, parse_date, parse_priority, xp_flash

courses_bp = Blueprint("courses", __name__)


def _back(course_id):
    return redirect(url_for("courses.detail", course_id=course_id))


# ── Courses ─────────────────────────────────────────────────────────────────


@courses_bp.route("/")
def index():
    courses = Course.query.order_by(Course.name).all()
    return render_template("courses/index.html", courses=courses)


def _fill_course(course, form):
    course.name = (form.get("name") or "").strip()[:200]
    course.code = (form.get("code") or "").strip()[:50] or None
    course.semester = (form.get("semester") or "").strip()[:50] or None
    course.color = (form.get("color") or "#4A90D9")[:7]


@courses_bp.route("/add", methods=["GET", "POST"])
def add():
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
    course = db.get_or_404(Course, course_id)
    return render_template("courses/detail.html", course=course, priorities=PRIORITIES)


@courses_bp.route("/<int:course_id>/edit", methods=["GET", "POST"])
def edit(course_id):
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
    todo = db.get_or_404(CourseTodo, todo_id)
    change = set_completed("course_todo", todo, not todo.completed)
    db.session.commit()
    xp_flash(change, todo.task)
    return back_to(url_for("courses.detail", course_id=todo.course_id))


@courses_bp.route("/todos/<int:todo_id>/delete", methods=["POST"])
def delete_todo(todo_id):
    todo = db.get_or_404(CourseTodo, todo_id)
    drop_award("course_todo", todo.id)
    db.session.delete(todo)
    db.session.commit()
    return _back(todo.course_id)


# ── Assignments ─────────────────────────────────────────────────────────────


@courses_bp.route("/<int:course_id>/assignments/add", methods=["POST"])
def add_assignment(course_id):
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
    assignment = db.get_or_404(Assignment, assignment_id)
    change = set_completed("assignment", assignment, not assignment.completed)
    db.session.commit()
    xp_flash(change, assignment.title)
    return back_to(url_for("courses.detail", course_id=assignment.course_id))


@courses_bp.route("/assignments/<int:assignment_id>/delete", methods=["POST"])
def delete_assignment(assignment_id):
    assignment = db.get_or_404(Assignment, assignment_id)
    drop_award("assignment", assignment.id)
    db.session.delete(assignment)
    db.session.commit()
    return _back(assignment.course_id)


# ── Exams ───────────────────────────────────────────────────────────────────


@courses_bp.route("/<int:course_id>/exams/add", methods=["POST"])
def add_exam(course_id):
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
    exam = db.get_or_404(Exam, exam_id)
    db.session.delete(exam)
    db.session.commit()
    return _back(exam.course_id)
