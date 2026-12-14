-- Register demo@example.com in the UI FIRST. Run only on a test database.
USE studybalance;
SET @uid = (SELECT user_id FROM users WHERE email='demo@example.com');
INSERT INTO courses(user_id,course_name,color) VALUES (@uid,'Python Programming','#2563EB'),(@uid,'Database Management','#16A34A');
SET @python = (SELECT course_id FROM courses WHERE user_id=@uid AND course_name='Python Programming');
SET @sql = (SELECT course_id FROM courses WHERE user_id=@uid AND course_name='Database Management');
INSERT INTO assignments(course_id,type_id,title,due_date,estimated_hours,priority,status) VALUES
(@python,2,'Python Project',CURRENT_DATE,5,'High','In Progress'),
(@sql,1,'SQL Homework',CURRENT_DATE+INTERVAL 1 DAY,3,'Medium','Not Started'),
(@sql,3,'Database Quiz',CURRENT_DATE-INTERVAL 2 DAY,2,'High','Not Started'),
(@python,5,'Read Chapter 5',CURRENT_DATE+INTERVAL 5 DAY,1,'Low','Not Started');
