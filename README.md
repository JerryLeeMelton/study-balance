# StudyBalance — Tim's modules
Python + Streamlit + MySQL, standalone integration starter. UI in English.

## Local run (Windows PowerShell)
1. Use an existing MySQL 8.0.16+ container. Check its published port with `docker ps`. Skip this step if MySQL is installed locally.
2. In MySQL Workbench or the mysql shell as administrator, execute `database/schema_demo.sql` on a **test** database. Create a local development account if needed (replace password):
   ```sql
   CREATE USER 'studybalance_user'@'%' IDENTIFIED BY 'replace_with_strong_password';
   GRANT SELECT, INSERT, UPDATE, DELETE ON studybalance.* TO 'studybalance_user'@'%';
   ```
   Restrict access to local development; do not expose MySQL publicly. If using the team's schema, skip schema_demo.sql.
3. Open this directory in VS Code. Run:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```
4. Edit `.env` with your actual DB user, password, host and published port. Never commit `.env`.
5. Start:
   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```
   Open http://localhost:8501.
6. Register demo@example.com with your own password, sign in, edit profile. Then execute `database/sample_calendar.sql` once on the demo database. Open Calendar and check events, filter, click details. Sample dates are relative to the DB server date.
7. Run `python -m unittest discover -s tests` using the virtual environment.

## Integrate with team
- `app.py` is a standalone runner, not a replacement for the shared app. Import the four `render()` functions in the team router.
- `modules.auth.session.require_user()` returns authenticated user ID or stops the page. All protected pages must call it. `logout()` clears the session. Browser refresh/new session may require login again.
- `database.connection.query` is a provisional shared adapter: replace or agree on it with other developers. Parameterized queries; no global cached user-specific data.
- DB schema and seed are only for independent testing. No analytics views or other developers' screens are included.
- Argon2 password hashing; agree on format with team. Calendar derives urgency in Python for standalone run; switch to the team's urgency view after agreeing its columns and timezone semantics.
- Time zone is manually editable with Chicago default, not detected from browser. Calendar includes archived-course history and completed items; upcoming list excludes completed. Confirm archived course visibility with team.
- Password policy (8–128 characters), session lifetime and UI layout are provisional. Production deployment needs HTTPS, login throttling, secure DB configuration, and a reviewed authentication/session policy.

## Manual acceptance checks
- Register a valid account; reject duplicate email, invalid email, mismatched passwords and invalid timezone.
- Correct login works; incorrect password fails. Logout stops protected access.
- Edit own profile, duplicate email rejected; changing capacity persists.
- Calendar month and course filter work; overdue red, completed not overdue, click deadline for details; upcoming list excludes completed/past assignments.
- Register a second user; verify no first-user courses or assignments appear. Test direct calls with second user's ID and first user's course ID: result must be empty.
- Check December to January boundaries and timezone date around midnight.

Scope: FR-001–006 and FR-030–035; BR-001, BR-005, BR-008. Integration and live MySQL/Streamlit tests remain necessary.
