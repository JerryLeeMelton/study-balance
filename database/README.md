# The StudyBalance database

Everything about the database lives in this folder:

| File | What it is |
|---|---|
| `schema.sql` | The official tables and views, built from the ERD in the project documentation |
| `setup_database.py` | Builds the database and loads the sample data. Run `python -m database.setup_database` |
| `demo_data.py` | The demo students, with due dates that move with today's date |
| `connection.py` | `query()`, the function every page uses to talk to the database |

The sample students come from the CSV files in the `data/` folder.

## Sample logins

Every account uses the password `password123`.

| Email | Who they are |
|---|---|
| `demo@example.com` | **The demo student.** Overloaded this week (114%), with overdue work, items due today and tomorrow, and an archived course |
| `balanced@example.com` | A Normal workload (57%) |
| `light@example.com` | A Light workload (6%) |
| `new@example.com` | A brand new account with no courses yet, for testing empty pages |
| `user001@example.com` to `user050@example.com` | 50 students from the CSV files, with 3 courses each |

The demo students' due dates are set relative to the day you run the setup, so re-run it if your copy is more than a day or two old.

The CSV students' due dates run from September to early December 2026, so all of their unfinished work shows as overdue.

## Reading data from your page

Use `query()` with `%s` placeholders. Never paste values into the SQL text yourself.

```python
import streamlit as st

from database.connection import query
from modules.auth.session import require_user

user_id = require_user()

workload = query('SELECT * FROM v_weekly_workload WHERE user_id = %s', (user_id,))[0]
st.metric('Workload', f"{workload['workload_percent']}%", workload['workload_level'])

courses = query('SELECT * FROM v_course_progress WHERE user_id = %s AND course_status = %s',
                (user_id, 'Active'))
```

`query()` returns a list of dictionaries, one per row. Numbers come back as ordinary `int` and `float` values, so you can pass them straight to charts.

**Always filter by `user_id`.** Students may only see their own data (FR-006, BR-001). Every view has a `user_id` column for this. The `assignments` table doesn't, so join it to `courses`:

```sql
SELECT a.* FROM assignments a
JOIN courses c ON c.course_id = a.course_id
WHERE c.user_id = %s
```

## Tables

The four tables match the ERD exactly: `users`, `courses`, `assignments` and `assignment_types`. See the ERD in the project documentation for every column.

There is one extra table that isn't in the ERD: `course_status_history`. The Courses page adds a row to it each time a course is archived or restored, with the reason the student picked and the course's progress at that moment. Only the Courses page writes to it.

The database enforces these rules itself, so a bad save fails with an error:

- Email must be unique.
- A student can't have two courses with the same name.
- Daily study capacity must be more than 0 and no more than 24.
- A course's end date can't be before its start date.
- Estimated hours must be more than 0, and every assignment needs a due date.
- A course with assignments can't be deleted (archive it instead).

Your page still has to set these columns itself:

- `assignments.completed_at` when the status changes to Completed (and back to `NULL` if it changes back)
- `courses.archived_at` when a course is archived

`updated_at` updates by itself.

Assignment types (`assignment_types`): 1 Homework, 2 Project, 3 Quiz, 4 Exam, 5 Reading, 6 Research, 7 Other.

## Views

Views are saved queries that you read like tables. They work out urgency, workload and progress every time you read them, so the numbers are always current and never need saving.

"Today" is the date on the computer running MySQL.

### `v_assignment_urgency`: one row per unfinished assignment

Used by: Dashboard (priority tasks, overdue, upcoming).

The Assignments and Calendar pages work out urgency in Python instead, with `urgency()` in `utils/dates.py`. It follows the same rules, but uses the student's own time zone to decide what "today" is.

| Column | Meaning |
|---|---|
| `assignment_id`, `user_id`, `course_id` | IDs |
| `course_name`, `course_color`, `course_status` | From the course |
| `assignment_type` | Homework, Project, and so on |
| `title`, `due_date`, `estimated_hours`, `priority`, `status` | From the assignment |
| `days_until_due` | 0 = today, negative = overdue |
| `urgency` | Overdue, Critical (today), Urgent (1–2 days), Upcoming (3–7 days) or Normal (8+ days) |
| `is_overdue` | 1 if overdue, otherwise 0 |
| `recommended_order` | 1, 2, 3… Sort by this for the recommended order: urgency, then priority, then due date. Work in archived courses comes last |
| `urgency_rank`, `priority_rank` | The numbers behind `recommended_order` |

Completed assignments aren't in this view. To list all assignments with urgency, `LEFT JOIN` the view on `assignment_id`. Completed rows will have no urgency.

### `v_weekly_workload`: one row per user

Used by: Dashboard (workload), Analytics (workload analysis).

| Column | Meaning |
|---|---|
| `open_items` | Unfinished assignments that count toward this week |
| `required_hours` | Their total estimated hours |
| `daily_study_capacity` | From the user's profile |
| `available_hours` | `daily_study_capacity` × 7 |
| `extra_hours_needed` | How far over capacity the student is (0 if they aren't) |
| `workload_percent` | `required_hours` ÷ `available_hours`, as a whole-number percentage |
| `workload_level` | Light (up to 50%), Normal (up to 80%), Heavy (up to 100%) or Overloaded (over 100%) |

Show the overload warning when `workload_level` is `Overloaded` (BR-012).

This week's work means every unfinished assignment due in the next 7 days (today plus 6 more days), plus anything already overdue. Only active courses count.

### `v_weekly_workload_by_course`: one row per active course

Used by: Analytics (hours by course).

Columns: `user_id`, `course_id`, `course_name`, `course_color`, `open_items` and `required_hours`, counted the same way as `v_weekly_workload`. Every active course is listed, including those with nothing due (0 hours).

### `v_course_progress`: one row per course

Used by: Courses page, Dashboard and Analytics (progress by course).

| Column | Meaning |
|---|---|
| `course_name`, `course_color`, `course_status` | From the course (includes archived courses) |
| `total_assignments`, `completed_assignments`, `pending_assignments`, `overdue_assignments` | Counts. Pending means not completed yet, so it includes overdue |
| `progress_percent` | Completed ÷ total, as a whole-number percentage. 0 for a course with no assignments |

Use `total_assignments = 0` to decide whether to show the Delete button (BR-011).

### `v_user_progress`: one row per user

Used by: Dashboard (totals), Analytics (progress tracking).

| Column | Meaning |
|---|---|
| `total_assignments`, `completed_assignments`, `in_progress_assignments`, `not_started_assignments` | Counts by status |
| `pending_assignments` | Everything not completed, including overdue |
| `overdue_assignments` | Unfinished and past the due date |
| `completion_rate` | Completed ÷ total, as a whole-number percentage |
| `remaining_hours` | Estimated hours of all unfinished work |
| `active_courses` | Number of active courses |

## Where this differs from the project documents

- **In the views, "today" is the computer's date, not the date in the student's own time zone.** Working out each student's time zone inside MySQL needs extra setup that most MySQL installs don't include. All sample students are in Chicago, and the demo runs on one computer, so the result is the same.
- **Workload by course is its own view** (`v_weekly_workload_by_course`) instead of a second level inside `v_weekly_workload`. That keeps each view to one row per thing.
- **The CSV's Presentation type becomes Other**, because Presentation isn't one of the seven official types.
- **The workload window is 7 days, as the ERD says.** The requirements' 125% example uses a 3-day window, so its numbers won't match this view.

## Changing the sample data

Edit the CSV files in `data/` or the students in `demo_data.py`, then run `python -m database.setup_database` again.

To change a table or view, edit `schema.sql`, run the setup again, and let the team know, since everyone needs to re-run it.
