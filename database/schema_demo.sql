-- Standalone testing only. Use the team's canonical schema for integration.
CREATE DATABASE IF NOT EXISTS studybalance CHARACTER SET utf8mb4;
USE studybalance;
CREATE TABLE IF NOT EXISTS users (
 user_id INT AUTO_INCREMENT PRIMARY KEY, first_name VARCHAR(50) NOT NULL,
 last_name VARCHAR(50) NOT NULL, email VARCHAR(255) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL, daily_study_capacity DECIMAL(4,1) NOT NULL CHECK(daily_study_capacity > 0 AND daily_study_capacity <= 24),
 time_zone VARCHAR(64) NOT NULL, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS courses (
 course_id INT AUTO_INCREMENT PRIMARY KEY,user_id INT NOT NULL,course_name VARCHAR(100) NOT NULL,
 instructor VARCHAR(100),description TEXT,start_date DATE,end_date DATE,color CHAR(7),
 status ENUM('Active','Archived') NOT NULL DEFAULT 'Active',archived_at DATETIME,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(user_id,course_name), INDEX(user_id,status), FOREIGN KEY(user_id) REFERENCES users(user_id),
 CHECK(end_date IS NULL OR start_date IS NULL OR end_date >= start_date)
);
CREATE TABLE IF NOT EXISTS assignment_types (type_id TINYINT PRIMARY KEY,name VARCHAR(30) NOT NULL UNIQUE,description VARCHAR(100));
CREATE TABLE IF NOT EXISTS assignments (
 assignment_id INT AUTO_INCREMENT PRIMARY KEY,course_id INT NOT NULL,type_id TINYINT NOT NULL,
 title VARCHAR(200) NOT NULL,description TEXT,due_date DATE NOT NULL,estimated_hours DECIMAL(5,1) NOT NULL CHECK(estimated_hours>0),
 priority ENUM('Low','Medium','High') NOT NULL DEFAULT 'Medium',status ENUM('Not Started','In Progress','Completed') NOT NULL DEFAULT 'Not Started',
 completed_at DATETIME,notes TEXT,created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 INDEX(course_id,due_date),INDEX(status),INDEX(title),FOREIGN KEY(course_id) REFERENCES courses(course_id) ON DELETE RESTRICT,
 FOREIGN KEY(type_id) REFERENCES assignment_types(type_id)
);
INSERT IGNORE INTO assignment_types(type_id,name) VALUES (1,'Homework'),(2,'Project'),(3,'Quiz'),(4,'Exam'),(5,'Reading'),(6,'Research'),(7,'Other');
