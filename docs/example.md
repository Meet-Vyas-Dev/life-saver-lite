---
file_format: mystnb
kernelspec:
  name: life-saver-lite-docs
  language: python
---

# Worked example: a week of studying

This example uses Life Saver Lite from Python, without the browser. We plan a
week for one course, complete everything, and see how much XP it earns, which
level and rank it reaches, and how the life stats change.

All the output on this page is computed when the documentation is built.

## The rules in numbers

Each level-up needs 25 XP more than the one before:

```{code-cell} ipython3
from life_saver_lite.gamification import level_from_xp, rank_for_level, xp_for_next_level

[xp_for_next_level(level) for level in range(1, 6)]
```

So 230 XP in total means level 3, with 5 XP already earned towards level 4
(100 + 125 = 225 XP to reach level 3):

```{code-cell} ipython3
level, xp_into_level = level_from_xp(230)
level, xp_into_level, rank_for_level(level)
```

## Create an app with a temporary database

{func}`~life_saver_lite.create_app` normally uses the database in your data
folder. Passing a `test_config` with `sqlite://` gives it an empty in-memory
database instead, so this example never touches your real data:

```{code-cell} ipython3
from life_saver_lite import create_app, db
from life_saver_lite.models import Assignment, Course, CourseTodo, Task

app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://", "SECRET_KEY": "example"})
```

## Plan the week

A course with an assignment and two to-dos, plus two personal tasks. Database
work needs an *application context*, which the `with` block provides.
`flush()` sends the new rows to the database so that they get an `id`:

```{code-cell} ipython3
with app.app_context():
    course = Course(name="Open Source Software Development", code="OSS")
    db.session.add(course)
    db.session.flush()

    week = [
        ("assignment", Assignment(course_id=course.id, title="Project report", priority="high")),
        ("course_todo", CourseTodo(course_id=course.id, task="Prepare presentation slides")),
        ("course_todo", CourseTodo(course_id=course.id, task="Read lecture notes", priority="low")),
        ("task", Task(task="Go to the gym")),
        ("task", Task(task="Book train tickets", priority="high")),
    ]
    db.session.add_all(item for _, item in week)
    db.session.commit()
```

## Complete everything

{func}`~life_saver_lite.gamification.set_completed` marks an item as done and
returns the XP it earned:

```{code-cell} ipython3
from life_saver_lite.gamification import set_completed

with app.app_context():
    for kind, item in week:
        item = db.session.merge(item)
        gained = set_completed(kind, item, True)
        name = item.title if kind == "assignment" else item.task
        print(f"{gained:>3} XP  {name}")
    db.session.commit()
```

The high-priority assignment earns 22 XP (15 × 1.5 = 22.5, rounded to the
nearest even number). The presentation counts as communication, the lecture
notes as learning, and the train tickets as coordination.

## Level, rank and life stats

```{code-cell} ipython3
from life_saver_lite.gamification import life_stats, status

with app.app_context():
    progress = status()
    stats = life_stats()

{key: progress[key] for key in ("total_xp", "level", "rank", "xp_in_level", "xp_per_level")}
```

```{code-cell} ipython3
stats
```

43 XP isn't enough for level 2 yet (that needs 100). Each stat starts at 10
and gains 1 for every 5 XP: STR got 22 XP from the assignment, so it rose to
14, while INT got only 3 XP and stays at 10.

## Undo a completion

Marking an item as not done removes its XP again, so ticking a box twice
can't farm XP:

```{code-cell} ipython3
with app.app_context():
    gym = db.session.merge(week[3][1])
    print(set_completed("task", gym, False))
    db.session.commit()
    print(status()["total_xp"])
```

Marking the gym task as not done removed its 5 XP, so the total is back to 38.