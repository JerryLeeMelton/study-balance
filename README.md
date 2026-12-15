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

## Local run (macOS Terminal)
1. Start MySQL 8.0.16+:
   - **Docker:** check the published port with `docker ps` (the left side of `0.0.0.0:XXXX->3306`).
   - **Homebrew:** `brew services start mysql` (port 3306).
   - The `mysql` shell is optional if you use MySQL Workbench (see below). Without a local install: `brew install mysql-client`, or use `docker exec -it <container_name> mysql -u root -p`.
2. As administrator (root), execute the schema on a **test** database, then create the development account (replace password):
   ```bash
   mysql -h 127.0.0.1 -P <port> -u root -p < database/schema_demo.sql
   mysql -h 127.0.0.1 -P <port> -u root -p
   ```
   ```sql
   CREATE USER 'studybalance_user'@'%' IDENTIFIED BY 'replace_with_strong_password';
   GRANT SELECT, INSERT, UPDATE, DELETE ON studybalance.* TO 'studybalance_user'@'%';
   ```
   The schema must be run as root: `studybalance_user` has no CREATE privilege. If the user already exists with an unknown password, reset it with `ALTER USER 'studybalance_user'@'%' IDENTIFIED BY '...';`. If using the team's schema, skip schema_demo.sql.
3. In this directory, run:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   ```
4. Edit `.env`: `DB_PORT` = your published port, `DB_USER`/`DB_PASSWORD` = exactly what you used in `CREATE USER`. Keep `DB_NAME=studybalance` (it must match the `GRANT`). Never commit `.env`.
5. Verify the connection before starting the app (the UI only shows a generic "Database unavailable" message):
   ```bash
   python -c "from database.connection import query; print(query('SELECT COUNT(*) n FROM users'))"
   ```
   Expected: `[{'n': 0}]`. See **Troubleshooting** below if it fails.
6. Start:
   ```bash
   # ensure the virtual environment is running
   source .venv/bin/activate
   
   # run the app
   streamlit run app.py
   ```
   Open http://localhost:8501.
7. Same as Windows step 6: register demo@example.com, sign in, edit profile, then execute `database/sample_calendar.sql` once (as root) and check the Calendar.
8. Run `python -m unittest discover -s tests` with the virtual environment active (`source .venv/bin/activate` in each new Terminal window).

## MySQL Workbench (Windows or macOS)
Alternative to the mysql shell for all database steps. The Python steps still run in the terminal.
1. **Root connection:** click **+** next to "MySQL Connections". Hostname `127.0.0.1`, Port = your published port, Username `root`. Click **Test Connection**, then **OK** and open it.
2. **Schema:** **File → Open SQL Script** → `database/schema_demo.sql` → click the lightning bolt (Execute All). Click refresh in the **Schemas** panel to see `studybalance`.
3. **App user (option A, SQL):** **File → New Query Tab**, paste the `CREATE USER` and `GRANT` statements above, and execute.
4. **App user (option B, UI):** **Administration → Users and Privileges → Add Account**. Login Name `studybalance_user`, Limit to Hosts Matching `%`, set the password, **Apply**. Then **Schema Privileges → Add Entry** → Selected schema `studybalance` → tick SELECT, INSERT, UPDATE, DELETE → **Apply**.
5. **Verify credentials:** create a second connection with Username `studybalance_user` and click **Test Connection**. If it succeeds, the same values will work in `.env`.
6. **Sample data:** after registering demo@example.com in the app, open `database/sample_calendar.sql` in the root connection and Execute All.

## Troubleshooting (database connection)
| Error | Likely cause |
|---|---|
| `KeyError: 'DB_USER'` | `.env` missing or not in the project root |
| `1045 Access denied` | `DB_USER`/`DB_PASSWORD` don't match the MySQL account |
| `2003 Can't connect` | Wrong `DB_PORT`/`DB_HOST`, or MySQL not running |
| `1049 Unknown database` | `schema_demo.sql` not executed, or `DB_NAME` wrong |
| `1142 command denied` | `GRANT` missing or granted on a different database |
| "Email already registered." | Duplicate email (expected behavior) |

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
