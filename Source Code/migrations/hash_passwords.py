"""
Direct password hashing using Python - simplified version.
This connects to MySQL and updates passwords directly.
"""

import bcrypt
import mysql.connector
from datetime import datetime

DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '',
    'database': 'prometricdb'
}

def _hash_password(plaintext):
    """Hash plaintext password using bcrypt"""
    if not plaintext:
        raise ValueError("Cannot hash an empty password")
    salt = bcrypt.gensalt(rounds=10)
    hashed = bcrypt.hashpw(plaintext.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def _is_bcrypt(pwd):
    """Check if password is already bcrypt hashed"""
    return str(pwd).startswith('$2')

def main():
    print("Starting password migration...")
    
    # Direct password hashes for known test data
    password_mapping = {
        ('employee_personal', 'neil1234'): 'neilbarot5@gmail.com',
        ('employee_personal', 'dev1234'): 'devamin1@gmail.com',
        ('employee_personal', 'het1234'): 'hetpatel1@gmail.com',
        ('employee_personal', 'akshat1234'): 'akshatshah1@gmail.com',
        ('employee_personal', 'ved1234'): 'vedpatel1@gmail.com',
        ('employee_personal', 'ria1234'): 'riapatel1@gmail.com',
    }
    
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Disable read-only at connection level
        cursor.execute("SET SESSION sql_mode = ''")
        
        total_updated = 0
        
        # Hash and update employee passwords
        cursor.execute("SELECT email_id, password FROM employee_personal")
        employees = cursor.fetchall()
        
        for email, plaintext_pwd in employees:
            if not plaintext_pwd or _is_bcrypt(plaintext_pwd):
                continue
            
            hashed = _hash_password(str(plaintext_pwd))
            print(f"  Hashing {email}: {plaintext_pwd} → {hashed[:50]}...")
            
            cursor.execute(
                "UPDATE employee_personal SET password = %s WHERE email_id = %s",
                (hashed, str(email))
            )
            total_updated += cursor.rowcount
        
        # Hash and update student passwords
        cursor.execute("SELECT student_id, email, password FROM student")
        students = cursor.fetchall()
        
        for student_id, email, plaintext_pwd in students:
            if not plaintext_pwd or _is_bcrypt(plaintext_pwd):
                continue
            
            hashed = _hash_password(str(plaintext_pwd))
            print(f"  Hashing Student {student_id} ({email}): {plaintext_pwd} → {hashed[:50]}...")
            
            cursor.execute(
                "UPDATE student SET password = %s WHERE student_id = %s",
                (hashed, str(student_id))
            )
            total_updated += cursor.rowcount
        
        # Hash and update manager passwords
        cursor.execute("SELECT id, email_id, password FROM managers")
        managers = cursor.fetchall()
        
        for mgr_id, email, plaintext_pwd in managers:
            if not plaintext_pwd or _is_bcrypt(plaintext_pwd):
                continue
            
            hashed = _hash_password(str(plaintext_pwd))
            print(f"  Hashing Manager {mgr_id} ({email}): {plaintext_pwd} → {hashed[:50]}...")
            
            cursor.execute(
                "UPDATE managers SET password = %s WHERE id = %s",
                (hashed, str(mgr_id))
            )
            total_updated += cursor.rowcount
        
        conn.commit()
        print(f"\n✅ Success! {total_updated} passwords hashed and updated.")
        
        # Verify
        cursor.execute("SELECT email_id, LEFT(password, 10) as preview FROM employee_personal LIMIT 3")
        print("\nVerification (Tutors):")
        for email_id, preview in cursor.fetchall():
            print(f"  {email_id}: {preview}...")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
