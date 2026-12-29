"""Database tables.

A course has assignments, exams and to-dos. Tasks are personal to-dos that
don't belong to a course. Every completed item earns XP once, recorded as an
XpAward (see gamification.py).
"""

from datetime import date, datetime

from life_saver_lite import db

#: Allowed priority values, from most to least urgent.
PRIORITIES = ("high", "medium", "low")


class Course(db.Model):
    """A course, with its assignments, exams and to-dos.

    Deleting a course also deletes its assignments, exams and to-dos.

    Attributes:
        id (int): Primary key.
        name (str): Course name (required, up to 200 characters).
        code (str | None): Course code, such as ``"PHY101"``.
        semester (str | None): Semester label, such as ``"WS 2026"``.
        color (str): Hex colour used in the interface. Defaults to
            ``"#4A90D9"``.
        created_at (datetime.datetime): When the course was added (local
            time).
        assignments (list[Assignment]): The course's assignments, by due date.
        exams (list[Exam]): The course's exams, by date.
        todos (list[CourseTodo]): The course's to-dos, in the order they were
            added.
    """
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
        """Count the course's open to-dos and assignments.

        Returns:
            int: Number of to-dos and assignments not yet completed. Exams are
            not counted.
        """
        return sum(1 for t in self.todos if not t.completed) + sum(1 for a in self.assignments if not a.completed)


class Assignment(db.Model):
    """An assignment that belongs to a course.

    Completing it earns XP (see
    :func:`life_saver_lite.gamification.classify`).

    Attributes:
        id (int): Primary key.
        course_id (int): ``id`` of the course it belongs to. ``course`` gives
            the :class:`Course` itself.
        title (str): What the assignment is (required, up to 300 characters).
        due_date (datetime.date | None): When it is due.
        priority (str): ``"high"``, ``"medium"`` or ``"low"``. Defaults to
            ``"medium"``.
        completed (bool): Whether it is done. Defaults to False.
        completed_at (datetime.datetime | None): When it was completed.
    """
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    title = db.Column(db.String(300), nullable=False)
    due_date = db.Column(db.Date)
    priority = db.Column(db.String(10), default="medium")
    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)


class Exam(db.Model):
    """An exam that belongs to a course. Exams don't earn XP.

    Attributes:
        id (int): Primary key.
        course_id (int): ``id`` of the course it belongs to. ``course`` gives
            the :class:`Course` itself.
        title (str): Name of the exam (required, up to 300 characters).
        exam_date (datetime.date | None): When the exam takes place.
        location (str | None): Where it takes place (up to 200 characters).
    """
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    title = db.Column(db.String(300), nullable=False)
    exam_date = db.Column(db.Date)
    location = db.Column(db.String(200))


class CourseTodo(db.Model):
    """A to-do that belongs to a course, such as "Read chapter 3".

    Completing it earns XP (see
    :func:`life_saver_lite.gamification.classify`).

    Attributes:
        id (int): Primary key.
        course_id (int): ``id`` of the course it belongs to. ``course`` gives
            the :class:`Course` itself.
        task (str): What to do (required, up to 500 characters).
        due_date (datetime.date | None): When it is due.
        priority (str): ``"high"``, ``"medium"`` or ``"low"``. Defaults to
            ``"medium"``.
        completed (bool): Whether it is done. Defaults to False.
        completed_at (datetime.datetime | None): When it was completed.
    """
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    task = db.Column(db.String(500), nullable=False)
    due_date = db.Column(db.Date)
    priority = db.Column(db.String(10), default="medium")
    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)


class Task(db.Model):
    """A personal to-do that doesn't belong to a course.

    Completing it earns XP (see
    :func:`life_saver_lite.gamification.classify`).

    Attributes:
        id (int): Primary key.
        task (str): What to do (required, up to 500 characters).
        notes (str | None): Extra details.
        due_date (datetime.date | None): When it is due.
        priority (str): ``"high"``, ``"medium"`` or ``"low"``. Defaults to
            ``"medium"``.
        completed (bool): Whether it is done. Defaults to False.
        completed_at (datetime.datetime | None): When it was completed.
        created_at (datetime.datetime): When the task was added (local time).
    """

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
        """bool: True if the task is open and its due date is before today."""
        return bool(self.due_date and not self.completed and self.due_date < date.today())


class XpAward(db.Model):
    """XP earned for one completed item.

    There is at most one row per item: the pair (``source_type``,
    ``source_id``) is unique. The row is deleted when the item is marked as
    not done or is deleted, so ticking a box twice can't farm XP.

    Attributes:
        id (int): Primary key.
        source_type (str): Kind of item: ``"task"``, ``"course_todo"`` or
            ``"assignment"``.
        source_id (int): ``id`` of the item in its own table.
        source_name (str | None): The item's text when the XP was earned (up
            to 500 characters).
        xp (int): XP earned, at least 1.
        stat (str): Life stat that received the XP: ``"str"``, ``"agi"``,
            ``"per"``, ``"int"`` or ``"vit"``.
        earned_at (datetime.datetime): When the XP was earned (local time).
    """

    __table_args__ = (db.UniqueConstraint("source_type", "source_id"),)
    id = db.Column(db.Integer, primary_key=True)
    source_type = db.Column(db.String(20), nullable=False)  # task, course_todo, assignment
    source_id = db.Column(db.Integer, nullable=False)
    source_name = db.Column(db.String(500))
    xp = db.Column(db.Integer, nullable=False)
    stat = db.Column(db.String(3), nullable=False)  # str, agi, per, int, vit
    earned_at = db.Column(db.DateTime, default=datetime.now, index=True)
