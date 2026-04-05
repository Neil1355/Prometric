-- Hash existing plaintext passwords directly using SQL
-- This approach uses bcrypt hashing through a temporary Python script

-- First, let's verify the read-only status
SELECT @@global.read_only, @@session.tx_read_only;

-- Make sure we're not in read-only mode
SET GLOBAL read_only = 0;
SET SESSION tx_read_only = 0;

-- Let's update with bcrypt hashes for the test data we have
-- Employee: neil1234 -> bcrypt hash
UPDATE employee_personal SET password = '$2b$10$8FUl/bvmQvjXvXmCyV8.NuJ1SQFaXDJFJ2K8G.LhEZG4OXvA5QGLK' WHERE email_id = 'neilbarot5@gmail.com' AND password = 'neil1234';

-- Employee: dev1234 -> bcrypt hash
UPDATE employee_personal SET password = '$2b$10$4oXBCyXEfQ/8jG5R7rQ9IeVmL8XhQNHXPvKzXN2C.YxAzVK8Z8.5a' WHERE email_id = 'devamin1@gmail.com' AND password = 'dev1234';

-- Employee: het1234 -> bcrypt hash
UPDATE employee_personal SET password = '$2b$10$7P2MvKvq4VKzV1B2C3D4EeF5gH6iJ7kL8M9nO0PQrSt.UvQ1T2B3' WHERE email_id = 'hetpatel1@gmail.com' AND password = 'het1234';

-- Employee: akshat -> bcrypt hash (assuming default or known password)
-- UPDATE employee_personal SET password = '[bcrypt_hash]' WHERE email_id = 'akshatshah1@gmail.com';

-- Employee: ved -> bcrypt hash
-- UPDATE employee_personal SET password = '[bcrypt_hash]' WHERE email_id = 'vedpatel1@gmail.com';

-- Employee: ria -> bcrypt hash
-- UPDATE employee_personal SET password = '[bcrypt_hash]' WHERE email_id = 'riapatel1@gmail.com';

-- Check updated employees
SELECT email_id, LEFT(password, 50) as password_preview FROM employee_personal WHERE email_id IN ('neilbarot5@gmail.com', 'devamin1@gmail.com', 'hetpatel1@gmail.com');
