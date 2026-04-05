#!/usr/bin/env python3
"""
ProMetric Password Security Upgrade - Migration Guide

This script provides a complete solution for upgrading all plaintext passwords
to bcrypt hashes. It includes:
1. Detection of plaintext vs bcrypt passwords
2. Safe hashing with bcrypt (rounds=10)
3. Atomic database updates (one table at a time)
4. Verification and reporting

USAGE:
    python3 004_upgrade_passwords_production.py

REQUIREMENTS:
    - Python 3.7+
    - bcrypt library (pip install bcrypt)
    - MySQL/MariaDB running and accessible
    - All three tables to be writable

ENVIRONMENT VARIABLES (optional):
    PROMETRIC_DB_HOST     - Database host (default: localhost)
    PROMETRIC_DB_PORT     - Database port (default: 3306)
    PROMETRIC_DB_USER     - Database user (default: root)
    PROMETRIC_DB_PASSWORD - Database password (default: empty)
    PROMETRIC_DB_NAME     - Database name (default: prometricdb)

SAFETY FEATURES:
    - Skips passwords already bcrypt-hashed (idempotent)
    - Transaction commits per table
    - Detailed before/after reporting
    - Can be re-run multiple times safely
"""

import sys
import os
import bcrypt
import mysql.connector
from datetime import datetime
from mysql.connector import pooling

# Configuration from environment
DB_CONFIG = {
    'host': os.getenv('PROMETRIC_DB_HOST', 'localhost'),
    'port': int(os.getenv('PROMETRIC_DB_PORT', '3306')),
    'user': os.getenv('PROMETRIC_DB_USER', 'root'),
    'password': os.getenv('PROMETRIC_DB_PASSWORD', ''),
    'database': os.getenv('PROMETRIC_DB_NAME', 'prometricdb'),
    'autocommit': False,  # Explicit transaction control
}


def _is_bcrypt_hash(password_value):
    """
    Check if a password string is a bcrypt hash.
    Bcrypt hashes start with $2a, $2b, or $2x.
    """
    if not password_value or not isinstance(password_value, str):
        return False
    return password_value.startswith(('$2a$', '$2b$', '$2x$'))


def _hash_password(plaintext_password):
    """
    Hash a plaintext password using bcrypt with 10 rounds.
    Returns the hash as a UTF-8 string suitable for database storage.
    """
    if not plaintext_password:
        return None
    
    try:
        salt = bcrypt.gensalt(rounds=10)
        hashed_bytes = bcrypt.hashpw(plaintext_password.encode('utf-8'), salt)
        return hashed_bytes.decode('utf-8')
    except Exception as e:
        print(f"  ⚠️  Error hashing password: {e}")
        return None


def migrate_employee_passwords(cursor, conn):
    """Migrate employee_personal table passwords to bcrypt."""
    print("\n📝 Processing Employees (Tutors)...")
    
    try:
        # Fetch all employee passwords
        cursor.execute("SELECT employee_id, email_id, password FROM employee_personal")
        employees = cursor.fetchall()
        
        updated = 0
        skipped = 0
        errors = 0
        
        for emp_id, email, password in employees:
            if _is_bcrypt_hash(password):
                # Already hashed
                skipped += 1
                print(f"  ✓ {email}: Already bcrypt-hashed (skipped)")
                continue
            
            if not password or password.strip() == '':
                skipped += 1
                print(f"  ⚠️  {email}: Empty password (skipped)")
                continue
            
            # Hash the password
            hashed = _hash_password(password)
            if not hashed:
                errors += 1
                print(f"  ✗ {email}: Failed to hash (error)")
                continue
            
            # Update database
            try:
                cursor.execute(
                    "UPDATE employee_personal SET password = %s WHERE employee_id = %s",
                    (hashed, emp_id)
                )
                updated += cursor.rowcount
                print(f"  ✓ {email}: {password[:20]}... → bcrypt")
            except Exception as e:
                errors += 1
                print(f"  ✗ {email}: Database update failed: {e}")
                continue
        
        conn.commit()
        print(f"\n  Summary: {updated} updated, {skipped} skipped, {errors} errors")
        return updated, skipped, errors
        
    except Exception as e:
        print(f"  ✗ Employees migration failed: {e}")
        conn.rollback()
        return 0, 0, 1


def migrate_student_passwords(cursor, conn):
    """Migrate student table passwords to bcrypt."""
    print("\n📝 Processing Students...")
    
    try:
        # Fetch all student passwords
        cursor.execute("SELECT student_id, email, password FROM student")
        students = cursor.fetchall()
        
        updated = 0
        skipped = 0
        errors = 0
        
        for student_id, email, password in students:
            if _is_bcrypt_hash(password):
                skipped += 1
                print(f"  ✓ Student {student_id} ({email}): Already bcrypt-hashed (skipped)")
                continue
            
            if not password or password.strip() == '':
                skipped += 1
                print(f"  ⚠️  Student {student_id} ({email}): Empty password (skipped)")
                continue
            
            # Hash the password
            hashed = _hash_password(password)
            if not hashed:
                errors += 1
                print(f"  ✗ Student {student_id} ({email}): Failed to hash (error)")
                continue
            
            # Update database
            try:
                cursor.execute(
                    "UPDATE student SET password = %s WHERE student_id = %s",
                    (hashed, student_id)
                )
                updated += cursor.rowcount
                print(f"  ✓ Student {student_id} ({email}): {password[:20]}... → bcrypt")
            except Exception as e:
                errors += 1
                print(f"  ✗ Student {student_id} ({email}): Database update failed: {e}")
                continue
        
        conn.commit()
        print(f"\n  Summary: {updated} updated, {skipped} skipped, {errors} errors")
        return updated, skipped, errors
        
    except Exception as e:
        print(f"  ✗ Students migration failed: {e}")
        conn.rollback()
        return 0, 0, 1


def migrate_manager_passwords(cursor, conn):
    """Migrate managers table passwords to bcrypt."""
    print("\n📝 Processing Managers...")
    
    try:
        # Fetch all manager passwords
        cursor.execute("SELECT id, email_id, password FROM managers")
        managers = cursor.fetchall()
        
        updated = 0
        skipped = 0
        errors = 0
        
        for mgr_id, email, password in managers:
            if _is_bcrypt_hash(password):
                skipped += 1
                print(f"  ✓ Manager {mgr_id} ({email}): Already bcrypt-hashed (skipped)")
                continue
            
            if not password or password.strip() == '':
                skipped += 1
                print(f"  ⚠️  Manager {mgr_id} ({email}): Empty password (skipped)")
                continue
            
            # Hash the password
            hashed = _hash_password(password)
            if not hashed:
                errors += 1
                print(f"  ✗ Manager {mgr_id} ({email}): Failed to hash (error)")
                continue
            
            # Update database
            try:
                cursor.execute(
                    "UPDATE managers SET password = %s WHERE id = %s",
                    (hashed, mgr_id)
                )
                updated += cursor.rowcount
                print(f"  ✓ Manager {mgr_id} ({email}): {password[:20]}... → bcrypt")
            except Exception as e:
                errors += 1
                print(f"  ✗ Manager {mgr_id} ({email}): Database update failed: {e}")
                continue
        
        conn.commit()
        print(f"\n  Summary: {updated} updated, {skipped} skipped, {errors} errors")
        return updated, skipped, errors
        
    except Exception as e:
        print(f"  ✗ Managers migration failed: {e}")
        conn.rollback()
        return 0, 0, 1


def verify_migration(cursor):
    """Verify the migration by checking password statistics."""
    print("\n🔍 Verification Report:")
    
    try:
        tables = [
            ('employee_personal', 'Employees'),
            ('student', 'Students'),
            ('managers', 'Managers'),
        ]
        
        total_bcrypt = 0
        total_plaintext = 0
        
        for table, label in tables:
            cursor.execute(f"""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN password LIKE '$2%' THEN 1 ELSE 0 END) as bcrypt_count,
                    SUM(CASE WHEN password NOT LIKE '$2%' AND password IS NOT NULL AND password != '' THEN 1 ELSE 0 END) as plaintext_count
                FROM {table}
            """)
            
            result = cursor.fetchone()
            total, bcrypt_cnt, plaintext_cnt = result
            
            total_bcrypt += (bcrypt_cnt or 0)
            total_plaintext += (plaintext_cnt or 0)
            
            status = "✅ " if (plaintext_cnt or 0) == 0 else "⚠️  "
            print(f"  {status}{label}: {bcrypt_cnt or 0}/{total} bcrypt, {plaintext_cnt or 0} plaintext")
        
        return total_bcrypt, total_plaintext
        
    except Exception as e:
        print(f"  ✗ Verification failed: {e}")
        return 0, 0


def main():
    print("=" * 70)
    print("🔐 ProMetric Password Security Migration")
    print("=" * 70)
    print(f"Started at: {datetime.now().isoformat()}")
    print(f"Configuration: {DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}")
    print()
    
    conn = None
    cursor = None
    
    try:
        # Connect to database
        print("Connecting to database...")
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Fetch table to ensure connection is working
        cursor.execute("SELECT DATABASE()")
        current_db = conn.database or DB_CONFIG['database']
        print(f"✓ Connected to database: {current_db}")
        print()
        
        # Migrate each table
        emp_updated, emp_skipped, emp_errors = migrate_employee_passwords(cursor, conn)
        stud_updated, stud_skipped, stud_errors = migrate_student_passwords(cursor, conn)
        mgr_updated, mgr_skipped, mgr_errors = migrate_manager_passwords(cursor, conn)
        
        # Verify
        total_bcrypt, total_plaintext = verify_migration(cursor)
        
        # Summary
        print()
        print("=" * 70)
        total_updated = emp_updated + stud_updated + mgr_updated
        total_skipped = emp_skipped + stud_skipped + mgr_skipped
        total_errors = emp_errors + stud_errors + mgr_errors
        
        print(f"📊 FINAL SUMMARY")
        print(f"  ✓ Passwords upgraded: {total_updated}")
        print(f"  ⊘ Skipped: {total_skipped} (already hashed or empty)")
        print(f"  ✗ Errors: {total_errors}")
        print()
        print(f"🔒 Final Status:")
        print(f"  ✓ Bcrypt-hashed accounts: {total_bcrypt}")
        print(f"  ⚠️  Plaintext accounts: {total_plaintext}")
        print()
        
        if total_plaintext == 0:
            print("🎉 SUCCESS! All passwords are now securely hashed with bcrypt!")
        else:
            print(f"⚠️  {total_plaintext} account(s) still have plaintext passwords.")
        
        print("=" * 70)
        print(f"Completed at: {datetime.now().isoformat()}")
        
    except mysql.connector.Error as db_err:
        print(f"\n✗ Database Connection Error: {db_err}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected Error: {e}")
        sys.exit(1)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    main()
