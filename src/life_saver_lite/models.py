"""Database tables.

A course has assignments, exams and to-dos. Tasks are personal to-dos that
don't belong to a course. Every completed item earns XP once, recorded as an
XpAward (see gamification.py).
"""

from datetime import date, datetime

from life_saver_lite import db

PRIORITIES = ("high", "medium", "low")


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    code = db.Column(db.String(50))
    semester = db.Column(db.String(50))
    color = db.Column(db.String(7), default="#4A90D9")
    created_at = db.Column(db.DateTime, default=datetime.now)

    assignments = db.relationship(
        "Assignment", backref="course", cascade="all, delete-orphan", order_by="Assignment.due_date"
    )
    exams = db.relationship("Exam", backref="course", cascade="all, delete-orphan", order_by="Exam.exam_date")
    todos = db.relationship("CourseTodo", backref="course", cascade="all, delete-orphan", order_by="CourseTodo.id")

    def open_count(self):
        return sum(1 for t in self.todos if not t.completed) + sum(1 for a in self.assignments if not a.completed)


class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    title = db.Column(db.String(300), nullable=False)
    due_date = db.Column(db.Date)
    priority = db.Column(db.String(10), default="medium")
    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)


class Exam(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    title = db.Column(db.String(300), nullable=False)
    exam_date = db.Column(db.Date)
    location = db.Column(db.String(200))


class CourseTodo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    task = db.Column(db.String(500), nullable=False)
    due_date = db.Column(db.Date)
    priority = db.Column(db.String(10), default="medium")
    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)


class Task(db.Model):
    """A personal to-do that doesn't belong to a course."""

    id = db.Column(db.Integer, primary_key=True)
    task = db.Column(db.String(500), nullable=False)
    notes = db.Column(db.Text)
    due_date = db.Column(db.Date)
    priority = db.Column(db.String(10), default="medium")
    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)

    @property
    def overdue(self):
        return bool(self.due_date and not self.completed and self.due_date < date.today())


class XpAward(db.Model):
    """XP for one completed item. Exactly one row per item; it's deleted again
    when the item is un-completed, so ticking a box twice can't farm XP."""

    __table_args__ = (db.UniqueConstraint("source_type", "source_id"),)
    id = db.Column(db.Integer, primary_key=True)
    source_type = db.Column(db.String(20), nullable=False)  # task, course_todo, assignment
    source_id = db.Column(db.Integer, nullable=False)
    source_name = db.Column(db.String(500))
    xp = db.Column(db.Integer, nullable=False)
    stat = db.Column(db.String(3), nullable=False)  # str, agi, per, int, vit
    earned_at = db.Column(db.DateTime, default=datetime.now, index=True)
