# StudyBalance

A web app that helps students manage courses and assignments, see what's due, and check whether their workload is realistic. Built with Python, Streamlit and MySQL.

## Before you start

You need these installed on your computer:

- **Python 3.10 or newer**
- **MySQL 8.0.16 or newer**, running, and its **root password**

## First-time setup

Open a terminal in the `study-balance` folder (in VS Code: **Terminal → New Terminal**), then follow these four steps.

**1. Create the virtual environment and install the packages**

macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

You'll see `(.venv)` at the start of the terminal line once the virtual environment is active.

**2. Add your MySQL password**

Make a copy of `.env.example` in the same folder and name it `.env`. Open `.env` and replace `your_mysql_root_password` with your MySQL root password. Don't share or commit `.env`.

**3. Build the database**

```bash
python -m database.setup_database
```

Type `y` when asked. This creates the `studybalance` database with all its tables and views, and fills it with sample students.

**4. Start the app**

```bash
streamlit run app.py
```

The app opens in your browser at http://localhost:8501. Log in with:

- Email: `demo@example.com`
- Password: `password123`

## Every time after that

Open a terminal in the `study-balance` folder, activate the virtual environment, and start the app:

```bash
source .venv/bin/activate     # macOS
.venv\Scripts\activate        # Windows

streamlit run app.py
```

After pulling new code from the team, also run `pip install -r requirements.txt`, in case the packages changed.

Press `Ctrl+C` in the terminal to stop the app.

## Resetting the sample data

Run step 3 again at any time to get a fresh copy of the sample data:

```bash
python -m database.setup_database
```

This erases everything in the database, including accounts you registered in the app.

## Working with the database

See [database/README.md](database/README.md) for the sample logins, the tables and views, and how to read them from your page.

## Running the tests

With the virtual environment active:

```bash
python -m unittest discover -s tests
```

## Troubleshooting

| What you see | What to do |
|---|---|
| `No database settings found` | The `.env` file is missing. Repeat step 2. Make sure the file is named exactly `.env` and is in the `study-balance` folder. |
| `1045 Access denied` | The password in `.env` is wrong. Check `DB_PASSWORD`. |
| `1044 Access denied for user ... to database` | `.env` uses an account that can't create databases (for example `studybalance_user` from the old setup). Set `DB_USER=root` and use the root password. |
| `2003 Can't connect` | MySQL isn't running. Start it (for example from MySQL Workbench or System Settings), then try again. |
| `1049 Unknown database` | The database hasn't been built yet. Run step 3. |
| `Your database is missing or out of date` (in the app) | A teammate changed the tables since you built your database. Run step 3 again. This erases the accounts and courses you added. |
| `command not found: python` (macOS) | Use `python3` instead, or activate the virtual environment first. |
| `running scripts is disabled on this system` (Windows) | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again. |
| `No module named streamlit` (or another package) | The virtual environment isn't active. Activate it, then try again. |

## Shared helpers

Use these instead of writing your own, so every page looks and behaves the same:

- `utils/display.py`: success messages, error messages, course colors and colored banners.
- `utils/navigation.py`: `go_to_page`, for a button that opens another page.
- `utils/dates.py`: today's date in the student's time zone, and how urgent an assignment is.

## Notes on the login, profile and calendar modules

- `modules.auth.session.require_user()` returns the signed-in user's ID or stops the page. All protected pages must call it. `logout()` clears the session. A browser refresh or new session may require logging in again.
- `database.connection.query` is the shared way to run SQL. Always use `%s` placeholders for values, and don't cache user-specific data globally.
- Passwords are hashed with Argon2.
- The Calendar and Assignments pages work out urgency in Python, with `urgency()` in `utils/dates.py`. The `v_assignment_urgency` view gives the same result, if you'd rather read it from the database.
- Time zone is editable on the profile, with Chicago as the default. The calendar includes archived-course history and completed items. The upcoming list leaves out completed items and archived courses.
- The calendar's CSS is in `modules/calendar/calendar_styles.py`.
- Password policy (8–128 characters), session lifetime and UI layout are provisional. Production deployment would need HTTPS, login throttling, secure database configuration, and a reviewed authentication and session policy.

### Manual acceptance checks

- Register a valid account; reject duplicate email, invalid email, mismatched passwords and invalid timezone.
- Correct login works; incorrect password fails. Logout stops protected access.
- Edit own profile, duplicate email rejected; changing capacity persists.
- Calendar month and course filter work; overdue red, completed not overdue, click deadline for details; upcoming list excludes completed/past assignments.
- Register a second user; verify no first-user courses or assignments appear. Test direct calls with second user's ID and first user's course ID: result must be empty.
- Check December to January boundaries and timezone date around midnight.

## Notes on the dashboard page

The Dashboard is the first page after logging in. It's in `modules/dashboard/` and follows the Dashboard wireframe (FR-049 to FR-055):

- `dashboard.py` lays out the page: this week's workload, the totals, what is due next, then progress.
- `dashboard_service.py` reads the unfinished assignments from the view `v_assignment_urgency` and sorts them into priority tasks, overdue and upcoming.
- The totals and the progress chart reuse the Analytics page's functions, so both pages always show the same figures.
- **New assignment** opens the form from the Assignments page in a pop-up.

The totals include archived courses, like the Analytics page. The workload and the lists only count active courses, so the Overdue total can be higher than the number of assignments in the Overdue list.

## Notes on the analytics page

The Analytics page is in `modules/analytics/` and follows the Analytics wireframe (FR-036 to FR-048):

- `analytics_service.py` reads the figures from the views `v_weekly_workload`, `v_weekly_workload_by_course`, `v_user_progress` and `v_course_progress`.
- `charts.py` draws the charts. To swap in a different chart, replace the body of a function there and keep its name and input. Any chart Streamlit can show works (Altair, `st.bar_chart`, `st.pyplot`, `st.plotly_chart`).
- `analytics.py` lays out the page: workload on top, progress below.

Workload counts active courses only. Progress counts every course, so archived courses appear in progress by course, marked "(archived)".

## Notes on the courses and assignments pages

Written by Ana (FR-007 to FR-029). The pages are in `modules/courses/` and `modules/assignments/`. Each folder has a page file (`courses.py`, `assignments.py`) and a `_service.py` file with the database queries.

- Archiving or restoring a course asks for a reason and a confirmation. Each one is saved in the `course_status_history` table, with the course's progress at that moment, and shown under "Course Activity". `course_status_service.py` handles this.
- Assignments in an archived course are read-only, and restoring the course makes them editable again.
- A course can only be deleted when it has no assignments (BR-011).
- Her tests are in `tests/test_ana_rules.py`.
