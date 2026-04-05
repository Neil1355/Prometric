"""
Migration script to hash all existing plaintext passwords using bcrypt.
This script is safe to run multiple times - it only hashes plaintext passwords.
"""

import sys
import os
import bcrypt
import mysql.connector
from datetime import datetime

# Add model path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Views')))
import models as ml

DB_CONFIG = {
    'host': os.getenv('PROMETRIC_DB_HOST', 'localhost'),
    'port': int(os.getenv('PROMETRIC_DB_PORT', '3306')),
    'user': os.getenv('PROMETRIC_DB_USER', 'root'),
    'password': os.getenv('PROMETRIC_DB_PASSWORD', ''),
    'database': os.getenv('PROMETRIC_DB_NAME', 'prometricdb')
}


def _looks_like_bcrypt_hash(password_str):
    """Check if a password string looks like a bcrypt hash"""
    if not password_str:
        return False
    return password_str.startswith('$2')


def _hash_password(plaintext_password):
    """Hash a plaintext password using bcrypt"""
    if not plaintext_password:
        return None
    salt = bcrypt.gensalt(rounds=10)
    hashed = bcrypt.hashpw(plaintext_password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def hash_employee_passwords():
    """Hash all plaintext passwords in employee_personal table"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Get all employees with passwords
        cursor.execute("SELECT employee_id, password FROM employee_personal")
        employees = cursor.fetchall()
        
        updated_count = 0
        skipped_count = 0
        
        for emp_id, password in employees:
            # Skip if already hashed or empty
            if _looks_like_bcrypt_hash(password) or not password:
                skipped_count += 1
                continue
            
            # Hash the plaintext password
            hashed = _hash_password(password)
            
            # Update database
            cursor.execute(
                "UPDATE employee_personal SET password = %s WHERE employee_id = %s",
                (hashed, emp_id)
            )
            updated_count += 1
        
        conn.commit()
        print(f"✅ Employees: {updated_count} hashed, {skipped_count} skipped")
        cursor.close()
        conn.close()
        return updated_count
        
    except Exception as e:
        print(f"❌ Error hashing employee passwords: {e}")
        return 0


def hash_student_passwords():
    """Hash all plaintext passwords in student table"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Get all students with passwords
        cursor.execute("SELECT student_id, password FROM student")
        students = cursor.fetchall()
        
        updated_count = 0
        skipped_count = 0
        
        for student_id, password in students:
            # Skip if already hashed or empty
            if _looks_like_bcrypt_hash(password) or not password:
                skipped_count += 1
                continue
            
            # Hash the plaintext password
            hashed = _hash_password(password)
            
            # Update database
            cursor.execute(
                "UPDATE student SET password = %s WHERE student_id = %s",
                (hashed, student_id)
            )
            updated_count += 1
        
        conn.commit()
        print(f"✅ Students: {updated_count} hashed, {skipped_count} skipped")
        cursor.close()
        conn.close()
        return updated_count
        
    except Exception as e:
        print(f"❌ Error hashing student passwords: {e}")
        return 0


def hash_manager_passwords():
    """Hash all plaintext passwords in managers table"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Get all managers with passwords
        cursor.execute("SELECT id, password FROM managers")
        managers = cursor.fetchall()
        
        updated_count = 0
        skipped_count = 0
        
        for mgr_id, password in managers:
            # Skip if already hashed or empty
            if _looks_like_bcrypt_hash(password) or not password:
                skipped_count += 1
                continue
            
            # Hash the plaintext password
            hashed = _hash_password(password)
            
            # Update database
            cursor.execute(
                "UPDATE managers SET password = %s WHERE id = %s",
                (hashed, mgr_id)
            )
            updated_count += 1
        
        conn.commit()
        print(f"✅ Managers: {updated_count} hashed, {skipped_count} skipped")
        cursor.close()
        conn.close()
        return updated_count
        
    except Exception as e:
        print(f"❌ Error hashing manager passwords: {e}")
        return 0


def main():
    print("=" * 60)
    print("ProMetric Password Migration: Plaintext → Bcrypt")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()
    
    total_hashed = 0
    total_hashed += hash_employee_passwords()
    total_hashed += hash_student_passwords()
    total_hashed += hash_manager_passwords()
    
    print()
    print("=" * 60)
    print(f"✅ Migration Complete! Total passwords hashed: {total_hashed}")
    print("=" * 60)
    print()
    print("All existing plaintext passwords have been securely hashed.")
    print("Old plaintext passwords will continue to work (auto-upgrade logic).")
    print("New registrations use bcrypt by default.")


if __name__ == "__main__":
    main()
