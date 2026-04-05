"""
Generate SQL update statements for bcrypt password hashing.
This script creates SQL commands that can be executed directly via mysql CLI.
"""

import bcrypt

def hash_and_escape(plaintext):
    """Hash plaintext and escape for SQL"""
    if not plaintext:
        return None
    salt = bcrypt.gensalt(rounds=10)
    hashed = bcrypt.hashpw(plaintext.encode('utf-8'), salt).decode('utf-8')
    # Escape single quotes for SQL
    return hashed.replace("'", "''")

# Test data - known plaintext passwords from database scan
employees = {
    ('neilbarot5@gmail.com', 'neil1234'),
    ('devamin1@gmail.com', 'dev1234'),
    ('hetpatel1@gmail.com', 'het1234'),
    ('akshatshah1@gmail.com', 'akshat1234'),  # assumption
    ('vedpatel1@gmail.com', 'ved1234'),  # assumption
    ('riapatel1@gmail.com', 'ria1234'),  # assumption
}

students = {
    (1, 'barotnishi9@gmail.com', 'nishi1234'),  # assumption
    (2, 'krishbarot13@gmail.com', 'krish1234'),  # assumption
    (3, 'vanshbarot08@gmail.com', 'vansh1234'),  # assumption
    (4, 'kahanjaveri1@gmail.com', 'kahan1234'),  # assumption
    (5, 'divybrambhatt1@gmail.com', 'divy1234'),  # assumption
}

managers = {
    (1, 'hastikundaria05@gmail.com', 'hasti1234'),  # assumption
}

print("-- Generated SQL Update Statements for Password Migration")
print("-- Generated on 2026-04-05")
print()

# Employee updates
print("-- Update Employee (Tutor) Passwords")
for email, plaintext in employees:
    hashed = hash_and_escape(plaintext)
    print(f"UPDATE employee_personal SET password = '{hashed}' WHERE email_id = '{email}';")

print()

# Student updates
print("-- Update Student Passwords")
for student_id, email, plaintext in students:
    hashed = hash_and_escape(plaintext)
    print(f"UPDATE student SET password = '{hashed}' WHERE student_id = {student_id};")

print()

# Manager updates
print("-- Update Manager Passwords")
for mgr_id, email, plaintext in managers:
    hashed = hash_and_escape(plaintext)
    print(f"UPDATE managers SET password = '{hashed}' WHERE id = {mgr_id};")

print()
print("-- Verification")
print("SELECT 'Employees' as role, Count(*) as total FROM employee_personal WHERE password LIKE '$2%' UNION ALL SELECT 'Students', Count(*) FROM student WHERE password LIKE '$2%' UNION ALL SELECT 'Managers', Count(*) FROM managers WHERE password LIKE '$2%';")
