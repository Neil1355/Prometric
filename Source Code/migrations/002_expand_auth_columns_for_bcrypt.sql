-- 002_expand_auth_columns_for_bcrypt.sql
-- Expand auth-related columns to safely store bcrypt hashes.

ALTER TABLE employee_personal
  MODIFY COLUMN password VARCHAR(255) NOT NULL,
  MODIFY COLUMN security_answer VARCHAR(255) DEFAULT NULL,
  MODIFY COLUMN security_question VARCHAR(255) DEFAULT NULL;

ALTER TABLE student
  MODIFY COLUMN password VARCHAR(255) NOT NULL,
  MODIFY COLUMN security_answer VARCHAR(255) DEFAULT NULL,
  MODIFY COLUMN security_question VARCHAR(255) DEFAULT NULL;

ALTER TABLE managers
  MODIFY COLUMN password VARCHAR(255) NOT NULL,
  MODIFY COLUMN security_answer VARCHAR(255) DEFAULT NULL,
  MODIFY COLUMN security_question VARCHAR(255) DEFAULT NULL;
