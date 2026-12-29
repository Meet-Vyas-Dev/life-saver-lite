Usage guide
===========

This guide explains how to install and run Life Saver Lite, what each page
does, and how you earn XP.

Installation
------------

Life Saver Lite needs Python 3.10 or newer. Clone the repository and install
it into a virtual environment:

.. code-block:: console

   git clone https://github.com/Meet-Vyas-Dev/life-saver-lite.git
   cd life-saver-lite
   python -m venv .venv
   .venv\Scripts\activate          # Windows; on macOS/Linux: source .venv/bin/activate
   python -m pip install .

Starting the app
----------------

.. code-block:: console

   life-saver-lite

Expected output:

.. code-block:: text

   Life Saver Lite 0.1.0: open http://127.0.0.1:5000  (Ctrl+C to stop)

Open http://127.0.0.1:5000 in your browser. Press :kbd:`Ctrl+C` in the
terminal to stop the app.

Command-line options:

.. list-table::
   :header-rows: 1

   * - Option
     - Default
     - Meaning
   * - ``--host``
     - ``127.0.0.1``
     - Address to listen on
   * - ``--port``
     - ``5000``
     - Port to listen on
   * - ``--debug``
     - off
     - Reload on code changes and show errors (development only)
   * - ``--version``
     -
     - Print the version and exit

You can also start the app with ``python -m life_saver_lite``.

The pages
---------

Dashboard
   Your level, rank and XP bar, the life-stats radar, the XP you earned most
   recently, the tasks and course to-dos that are due today or overdue (with a
   box to add a task quickly), and the assignments and exams in the next 14
   days.

Tasks
   Personal to-dos that don't belong to a course. Each task can have a due
   date, a priority (high, medium or low) and notes. Tick a task to complete
   it; tick it again to reopen it.

Courses
   Your courses. Open a course to manage its to-dos, assignments and exams.
   Deleting a course also deletes everything in it.

Earning XP
----------

Completing a task, course to-do or assignment earns XP **once**. If you mark
the item as not done, or delete it, its XP is removed again, so ticking a box
twice doesn't earn extra XP. Exams don't earn XP.

The amount depends on the kind of item, its wording and its priority. The
base XP is multiplied by the priority factor (high 1.5, medium 1, low 0.75)
and rounded:

.. list-table::
   :header-rows: 1

   * - Item
     - High
     - Medium
     - Low
   * - Assignment
     - 22
     - 15
     - 11
   * - Course to-do about writing, exercises, code or a report
     - 12
     - 8
     - 6
   * - Course to-do about a talk, presentation or teaching
     - 8
     - 5
     - 4
   * - Any other course to-do
     - 6
     - 4
     - 3
   * - Personal task
     - 8
     - 5
     - 4

Levels and ranks
~~~~~~~~~~~~~~~~

You start at level 1. Reaching level 2 takes 100 XP, and each further level
takes 25 XP more than the one before (100, 125, 150, ...). For example,
230 XP in total puts you at level 3, with 5 XP towards level 4.

Your rank depends on your level:

.. list-table::
   :header-rows: 1

   * - Rank
     - From level
     - Total XP needed
   * - E
     - 1
     - 0
   * - D
     - 5
     - 550
   * - C
     - 10
     - 1,800
   * - B
     - 20
     - 6,175
   * - A
     - 35
     - 17,425
   * - S
     - 50
     - 34,300

Life stats
~~~~~~~~~~

Every XP award also goes to one of five life stats, shown on the dashboard's
radar. Each stat starts at 10 and grows by 1 for every 5 XP earned in it.
Keywords in the item's text decide the stat:

.. list-table::
   :header-rows: 1

   * - Stat
     - Stands for
     - Example keywords
   * - STR
     - Output
     - exercise, homework, lab, write, code, report, project (all assignments count here)
   * - AGI
     - Coordination
     - personal tasks that match no other stat, such as admin or planning
   * - PER
     - Communication
     - present, presentation, talk, poster, seminar, teach
   * - INT
     - Learning
     - lecture, read, study, revise, notes (and course to-dos that match no other stat)
   * - VIT
     - Vitality
     - gym, run, workout, walk, yoga, sleep, cook, clean

Where your data is stored
-------------------------

Everything is saved in one SQLite file in ``~/.life_saver_lite/`` (on
Windows, ``C:\Users\<you>\.life_saver_lite\``), next to a generated
``secret_key`` file. To use another folder, set the
``LIFE_SAVER_LITE_DATA_DIR`` environment variable before starting the app:

.. code-block:: powershell

   $env:LIFE_SAVER_LITE_DATA_DIR = "D:\my-planner-data"
   life-saver-lite

To start again from scratch, stop the app and delete that folder.

Icons load from a CDN, so they only appear when you are online. Everything
else works offline.