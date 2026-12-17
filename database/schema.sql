-- =============================================================================
-- StudyBalance database schema
--
-- The official tables and views for the app, built from the ERD in the
-- project documentation. Don't run this file by hand: run
--
--     python -m database.setup_database
--
-- which creates the database, runs this file and loads the sample data.
--
-- Note for editors: the setup script splits this file on semicolons, so don't
-- put a semicolon inside a comment or a piece of text.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- Tables
--
-- Some words used below:
--     PRIMARY KEY   the ID that identifies each row
--     FOREIGN KEY   a link to a row in another table
--     UNIQUE KEY    no two rows can have the same value
--     KEY           makes searching by that column faster
--     CHECK         a rule every row has to follow
-- -----------------------------------------------------------------------------

-- One row per student account.
CREATE TABLE users (
    user_id              INT           NOT NULL AUTO_INCREMENT,
    first_name           VARCHAR(50)   NOT NULL,
    last_name            VARCHAR(50)   NOT NULL,
    email                VARCHAR(255)  NOT NULL,
    password_hash        VARCHAR(255)  NOT NULL,
    daily_study_capacity DECIMAL(4,1)  NOT NULL,  -- hours per day, every day of the week
    time_zone            VARCHAR(64)   NOT NULL,  -- for example America/Chicago
    created_at           DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (user_id),
    UNIQUE KEY uq_users_email (email),
    CONSTRAINT chk_users_capacity CHECK (daily_study_capacity > 0 AND daily_study_capacity <= 24)
);

-- One row per course. Each course belongs to one student.
CREATE TABLE courses (
    course_id    INT           NOT NULL AUTO_INCREMENT,
    user_id      INT           NOT NULL,
    course_name  VARCHAR(100)  NOT NULL,
    instructor   VARCHAR(100),
    description  TEXT,
    start_date   DATE,
    end_date     DATE,
    color        CHAR(7),                          -- hex code, for example #2563EB
    status       ENUM('Active', 'Archived') NOT NULL DEFAULT 'Active',
    archived_at  DATETIME,                         -- set when the course is archived
    created_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (course_id),
    UNIQUE KEY uq_courses_user_name (user_id, course_name),
    KEY idx_courses_user_status (user_id, status),
    CONSTRAINT fk_courses_user FOREIGN KEY (user_id) REFERENCES users (user_id),
    CONSTRAINT chk_courses_dates CHECK (end_date IS NULL OR start_date IS NULL OR end_date >= start_date)
);

-- The kinds of assignment, such as Homework or Quiz. The list is filled in below.
CREATE TABLE assignment_types (
    type_id      TINYINT       NOT NULL,
    name         VARCHAR(30)   NOT NULL,
    description  VARCHAR(100),

    PRIMARY KEY (type_id),
    UNIQUE KEY uq_assignment_types_name (name)
);

-- One row per assignment. Each assignment belongs to one course.
CREATE TABLE assignments (
    assignment_id    INT           NOT NULL AUTO_INCREMENT,
    course_id        INT           NOT NULL,
    type_id          TINYINT       NOT NULL,
    title            VARCHAR(200)  NOT NULL,
    description      TEXT,
    due_date         DATE          NOT NULL,       -- date only, no time
    estimated_hours  DECIMAL(5,1)  NOT NULL,
    priority         ENUM('Low', 'Medium', 'High') NOT NULL DEFAULT 'Medium',
    status           ENUM('Not Started', 'In Progress', 'Completed') NOT NULL DEFAULT 'Not Started',
    completed_at     DATETIME,                     -- set when status changes to Completed
    notes            TEXT,
    created_at       DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (assignment_id),
    KEY idx_assignments_course_due (course_id, due_date),
    KEY idx_assignments_status (status),
    KEY idx_assignments_title (title),
    -- RESTRICT: a course that still has assignments can't be deleted (BR-011).
    CONSTRAINT fk_assignments_course FOREIGN KEY (course_id) REFERENCES courses (course_id) ON DELETE RESTRICT,
    CONSTRAINT fk_assignments_type FOREIGN KEY (type_id) REFERENCES assignment_types (type_id),
    CONSTRAINT chk_assignments_hours CHECK (estimated_hours > 0)
);

-- Not in the ERD: added for the Courses page. One row each time a course is
-- archived or restored, with the reason the student gave and the course's
-- progress at that moment (BR-013).
CREATE TABLE course_status_history (
    event_id               INT           NOT NULL AUTO_INCREMENT,
    course_id              INT           NOT NULL,
    event_type             ENUM('Archive', 'Restore') NOT NULL,
    reason                 VARCHAR(100)  NOT NULL,
    explanation            TEXT,
    event_at               DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total_assignments      INT           NOT NULL DEFAULT 0,
    completed_assignments  INT           NOT NULL DEFAULT 0,
    pending_assignments    INT           NOT NULL DEFAULT 0,
    completion_percentage  DECIMAL(5,2)  NOT NULL DEFAULT 0.00,

    PRIMARY KEY (event_id),
    KEY idx_history_course_event (course_id, event_at),
    -- CASCADE: deleting an (empty) course also deletes its history rows.
    CONSTRAINT fk_history_course FOREIGN KEY (course_id) REFERENCES courses (course_id) ON DELETE CASCADE,
    CONSTRAINT chk_history_counts CHECK (completed_assignments >= 0 AND pending_assignments >= 0
                                         AND completed_assignments + pending_assignments = total_assignments),
    CONSTRAINT chk_history_percentage CHECK (completion_percentage BETWEEN 0 AND 100)
);

-- The fixed list of assignment types from the requirements.
INSERT INTO assignment_types (type_id, name, description) VALUES
    (1, 'Homework', 'Homework assignment'),
    (2, 'Project',  'Project'),
    (3, 'Quiz',     'Short test'),
    (4, 'Exam',     'Examination'),
    (5, 'Reading',  'Reading material'),
    (6, 'Research', 'Research assignment'),
    (7, 'Other',    'Other assignment');


-- -----------------------------------------------------------------------------
-- Views
--
-- Views are saved queries that you read like tables, for example
--     SELECT * FROM v_user_progress WHERE user_id = %s
-- Urgency, workload and progress are worked out every time a view is read, so
-- they always match the current data and are never stored.
--
-- "Today" is CURDATE(), the date on the computer that runs MySQL.
-- Every view has a user_id column. Always filter on it (BR-001).
-- -----------------------------------------------------------------------------

-- One row per unfinished assignment, with its urgency (FR-026 to FR-029).
-- Sort by recommended_order to list the most pressing work first: by urgency,
-- then priority (High first), then due date. Work in archived courses goes last.
CREATE VIEW v_assignment_urgency AS
SELECT
    ranked.*,
    ROW_NUMBER() OVER (
        PARTITION BY ranked.user_id
        ORDER BY ranked.course_status = 'Archived', ranked.urgency_rank, ranked.priority_rank,
                 ranked.due_date, ranked.assignment_id
    ) AS recommended_order
FROM (
    SELECT
        a.assignment_id,
        c.user_id,
        a.course_id,
        c.course_name,
        c.color AS course_color,
        c.status AS course_status,
        t.name AS assignment_type,
        a.title,
        a.due_date,
        a.estimated_hours,
        a.priority,
        a.status,
        DATEDIFF(a.due_date, CURDATE()) AS days_until_due,
        CASE
            WHEN a.due_date < CURDATE()                   THEN 'Overdue'
            WHEN a.due_date = CURDATE()                   THEN 'Critical'
            WHEN a.due_date <= CURDATE() + INTERVAL 2 DAY THEN 'Urgent'
            WHEN a.due_date <= CURDATE() + INTERVAL 7 DAY THEN 'Upcoming'
            ELSE 'Normal'
        END AS urgency,
        -- The same urgency as a number, so it sorts in the right order (1 = most urgent).
        CASE
            WHEN a.due_date < CURDATE()                   THEN 1
            WHEN a.due_date = CURDATE()                   THEN 2
            WHEN a.due_date <= CURDATE() + INTERVAL 2 DAY THEN 3
            WHEN a.due_date <= CURDATE() + INTERVAL 7 DAY THEN 4
            ELSE 5
        END AS urgency_rank,
        CASE a.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END AS priority_rank,
        a.due_date < CURDATE() AS is_overdue
    FROM assignments a
    JOIN courses c ON c.course_id = a.course_id
    JOIN assignment_types t ON t.type_id = a.type_id
    WHERE a.status <> 'Completed'
) AS ranked;

-- One row per active course: the work in that course that counts toward
-- this week's workload (FR-041). That is every unfinished assignment due in the
-- next 7 days (today plus 6), plus anything already overdue.
CREATE VIEW v_weekly_workload_by_course AS
SELECT
    c.user_id,
    c.course_id,
    c.course_name,
    c.color AS course_color,
    COUNT(a.assignment_id) AS open_items,
    COALESCE(SUM(a.estimated_hours), 0) AS required_hours
FROM courses c
LEFT JOIN assignments a
    ON  a.course_id = c.course_id
    AND a.status <> 'Completed'
    AND a.due_date <= CURDATE() + INTERVAL 6 DAY
WHERE c.status = 'Active'
GROUP BY c.user_id, c.course_id, c.course_name, c.color;

-- One row per user: required hours against available hours for the next
-- 7 days (FR-036 to FR-042). Show a warning when workload_level is Overloaded (BR-012).
CREATE VIEW v_weekly_workload AS
SELECT
    totals.user_id,
    totals.daily_study_capacity,
    totals.open_items,
    totals.required_hours,
    totals.available_hours,
    GREATEST(totals.required_hours - totals.available_hours, 0) AS extra_hours_needed,
    CAST(ROUND(100 * totals.required_hours / totals.available_hours) AS UNSIGNED) AS workload_percent,
    CASE
        WHEN totals.required_hours <= totals.available_hours * 0.5 THEN 'Light'
        WHEN totals.required_hours <= totals.available_hours * 0.8 THEN 'Normal'
        WHEN totals.required_hours <= totals.available_hours       THEN 'Heavy'
        ELSE 'Overloaded'
    END AS workload_level
FROM (
    SELECT
        u.user_id,
        u.daily_study_capacity,
        u.daily_study_capacity * 7 AS available_hours,
        CAST(COALESCE(SUM(w.open_items), 0) AS UNSIGNED) AS open_items,
        COALESCE(SUM(w.required_hours), 0) AS required_hours
    FROM users u
    LEFT JOIN v_weekly_workload_by_course w ON w.user_id = u.user_id
    GROUP BY u.user_id, u.daily_study_capacity
) AS totals;

-- One row per course, active or archived: assignment counts and progress
-- (FR-011, FR-044). progress_percent is 0 for a course with no assignments.
CREATE VIEW v_course_progress AS
SELECT
    c.user_id,
    c.course_id,
    c.course_name,
    c.color AS course_color,
    c.status AS course_status,
    COUNT(a.assignment_id) AS total_assignments,
    COUNT(CASE WHEN a.status = 'Completed' THEN 1 END) AS completed_assignments,
    COUNT(CASE WHEN a.status <> 'Completed' THEN 1 END) AS pending_assignments,
    COUNT(CASE WHEN a.status <> 'Completed' AND a.due_date < CURDATE() THEN 1 END) AS overdue_assignments,
    CAST(COALESCE(ROUND(100 * COUNT(CASE WHEN a.status = 'Completed' THEN 1 END) / COUNT(a.assignment_id)), 0) AS UNSIGNED) AS progress_percent
FROM courses c
LEFT JOIN assignments a ON a.course_id = c.course_id
GROUP BY c.user_id, c.course_id, c.course_name, c.color, c.status;

-- One row per user: overall progress across all their courses (FR-043, FR-045 to FR-049).
-- Pending means not completed yet, so it includes overdue work.
CREATE VIEW v_user_progress AS
SELECT
    u.user_id,
    COUNT(a.assignment_id) AS total_assignments,
    COUNT(CASE WHEN a.status = 'Completed' THEN 1 END) AS completed_assignments,
    COUNT(CASE WHEN a.status = 'In Progress' THEN 1 END) AS in_progress_assignments,
    COUNT(CASE WHEN a.status = 'Not Started' THEN 1 END) AS not_started_assignments,
    COUNT(CASE WHEN a.status <> 'Completed' THEN 1 END) AS pending_assignments,
    COUNT(CASE WHEN a.status <> 'Completed' AND a.due_date < CURDATE() THEN 1 END) AS overdue_assignments,
    CAST(COALESCE(ROUND(100 * COUNT(CASE WHEN a.status = 'Completed' THEN 1 END) / COUNT(a.assignment_id)), 0) AS UNSIGNED) AS completion_rate,
    COALESCE(SUM(CASE WHEN a.status <> 'Completed' THEN a.estimated_hours END), 0) AS remaining_hours,
    (SELECT COUNT(*) FROM courses ac WHERE ac.user_id = u.user_id AND ac.status = 'Active') AS active_courses
FROM users u
LEFT JOIN courses c ON c.user_id = u.user_id
LEFT JOIN assignments a ON a.course_id = c.course_id
GROUP BY u.user_id;
