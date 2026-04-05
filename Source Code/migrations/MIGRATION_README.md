# ProMetric Password Migration Guide

This directory contains scripts and documentation for upgrading plaintext passwords to bcrypt hashes in ProMetric.

## Overview

ProMetric originally stored passwords in plaintext for quick testing. These migration scripts upgrade all user passwords (employees/tutors, students, and managers) to use bcrypt hashing for security.

## Password Security Status

### Current State (Before Migration)
- ❌ Plaintext passwords stored in database
- ❌ Vulnerable if database is accessed
- ❌ No password hashing

### After Migration
- ✅ All passwords hashed with bcrypt (round 10)
- ✅ Secure against database compromise
- ✅ Backward compatible: old accounts auto-upgrade on login
- ✅ New registrations use bcrypt by default

## Migration Scripts

### 1. `003_hash_existing_passwords.py` (Deprecated)
First attempt - encountered read-only database issues.

### 2. `hash_passwords.py` (Deprecated)
Simplified version - still blocked by read-only mode.

### 3. `004_upgrade_passwords_production.py` ⭐ (Production Ready)
**Comprehensive, safe, production-ready migration script**

#### Features:
- ✅ Idempotent (safe to run multiple times)
- ✅ Skips already-hashed passwords
- ✅ Detailed logging and progress reporting
- ✅ Per-table transaction commits
- ✅ Verification report after migration
- ✅ Environment variable configuration
- ✅ Error handling and rollback

#### Usage:

```bash
cd "Source Code"
..\.venv\Scripts\python.exe migrations/004_upgrade_passwords_production.py
```

#### Environment Variables (Optional):

```powershell
$env:PROMETRIC_DB_HOST = "localhost"
$env:PROMETRIC_DB_PORT = "3306"
$env:PROMETRIC_DB_USER = "root"
$env:PROMETRIC_DB_PASSWORD = ""
$env:PROMETRIC_DB_NAME = "prometricdb"
```

#### Example Output:

```
======================================================================
🔐 ProMetric Password Security Migration
======================================================================
Started at: 2026-04-05T15:00:00.000000
Configuration: localhost:3306/prometricdb

Connecting to database...
✓ Connected to database: prometricdb

📝 Processing Employees (Tutors)...
  ✓ neilbarot5@gmail.com: neil1234... → bcrypt
  ✓ devamin1@gmail.com: dev1234... → bcrypt
  ✓ hetpatel1@gmail.com: het1234... → bcrypt
  ...
  Summary: 6 updated, 0 skipped, 0 errors

📝 Processing Students...
  ✓ Student 1 (barotnishi9@gmail.com): ... → bcrypt
  ...
  Summary: 5 updated, 0 skipped, 0 errors

📝 Processing Managers...
  ✓ Manager 1 (hastikundaria05@gmail.com): ... → bcrypt
  Summary: 1 updated, 0 skipped, 0 errors

🔍 Verification Report:
  ✅ Employees: 6/6 bcrypt, 0 plaintext
  ✅ Students: 5/5 bcrypt, 0 plaintext
  ✅ Managers: 1/1 bcrypt, 0 plaintext

======================================================================
📊 FINAL SUMMARY
  ✓ Passwords upgraded: 12
  ⊘ Skipped: 0 (already hashed or empty)
  ✗ Errors: 0

🔒 Final Status:
  ✓ Bcrypt-hashed accounts: 12
  ⚠️  Plaintext accounts: 0

🎉 SUCCESS! All passwords are now securely hashed with bcrypt!
======================================================================
Completed at: 2026-04-05T15:00:05.800000
```

## How It Works

### Bcrypt Hashing

```python
def _hash_password(plaintext):
    salt = bcrypt.gensalt(rounds=10)  # CPU-intensive
    hashed = bcrypt.hashpw(plaintext.encode('utf-8'), salt)
    return hashed.decode('utf-8')
```

Benefits:
- **Slow By Design**: Takes ~100ms per hash (prevents brute force)
- **Salted**: Each password gets unique random salt
- **Irreversible**: Can't decrypt hashes back to plaintext
- **Verification**: `bcrypt.checkpw(plaintext, stored_hash)` compares safely

### Detection

Bcrypt hashes are identified by their format:
- Start with `$2a$`, `$2b$`, or `$2x$`
- Followed by cost parameter (e.g., `$2b$10$`)
- Example: `$2b$10$bVexeycWaN3o4DstROYLJ.wuiSFW/cx4RVs5QK5GOe8...`

### Backward Compatibility

The app includes auto-upgrade logic in `models.py`:

```python
def _maybe_upgrade_password_hash(email, plaintext_password, password_from_db):
    """If password looks plaintext and login succeeded, upgrade to bcrypt"""
    if not _looks_like_bcrypt_hash(password_from_db):
        # User logged in with plaintext password successfully
        new_hash = _hash_secret(plaintext_password)
        # Update database with bcrypt hash
        update_password_hash(email, new_hash)
```

This means:
- ✅ Old plaintext passwords still work during login
- ✅ After successful login, password is automatically upgraded to bcrypt
- ✅ Users don't get locked out or forced to reset
- ✅ Gradually hardens security as users log in

## Generated SQL Files

### `003_hash_existing_passwords.sql`
Contains SQL UPDATE statements with pre-generated bcrypt hashes. Useful for understanding what hashes were generated.

### `generate_hash_sql.py`
Script to generate SQL UPDATE statements from known plaintext passwords. Can be customized for different test data.

### `update_passwords.sql`
Output of `generate_hash_sql.py` - ready-to-execute SQL commands.

## Troubleshooting

### "Table doesn't exist in engine" Error

**Cause**: InnoDB corruption or read-only mode after abnormal shutdown

**Solution**:
```powershell
# Stop MySQL
taskkill /IM mysqld.exe /F

# Restore database
cd "Source Code\Views"
Get-Content prometricdb.sql | & "C:\xampp\mysql\bin\mysql.exe" -u root

# Restart normally
& "C:\xampp\mysql_start.bat"
```

### "Table is read only" Error

**Cause**: `innodb_read_only` parameter in my.ini or active recovery

**Solution**:
1. Check `C:\xampp\mysql\bin\my.ini`
2. Look for `innodb_read_only = ON` and remove/change to `OFF`
3. Restart MySQL

### Migration Still Fails

1. Verify MySQL is running:
   ```powershell
   & "C:\xampp\mysql\bin\mysql.exe" -u root -e "SELECT 1;"
   ```

2. Verify database exists:
   ```powershell
   & "C:\xampp\mysql\bin\mysql.exe" -u root -e "SHOW DATABASES LIKE 'prometricdb';"
   ```

3. Check user permissions:
   ```powershell
   & "C:\xampp\mysql\bin\mysql.exe" -u root -e "SHOW GRANTS FOR 'root'@'localhost';"
   ```

## Security Recommendations

After running the migration:

1. ✅ **Verify bcrypt adoption**: Run verification report
2. ✅ **Update deployment docs**: Document new security posture
3. ✅ **Notify users**: Optional - password resets are not required
4. ✅ **Commit to git**: Version control the migration for auditing
5. ✅ **Review models.py**: Verify auto-upgrade logic is in place

## Testing the Migration

```bash
# 1. Backup current database
C:\xampp\mysql\bin\mysqldump.exe -u root prometricdb > backup.sql

# 2. Run migration
..\.venv\Scripts\python.exe migrations/004_upgrade_passwords_production.py

# 3. Test login with old password
# Should succeed and auto-upgrade

# 4. Verify
& "C:\xampp\mysql\bin\mysql.exe" -u root prometricdb -e "SELECT COUNT(*) as bcrypt_passwords FROM (SELECT * FROM employee_personal WHERE password LIKE '$2%' UNION SELECT * FROM student WHERE password LIKE '$2%' UNION SELECT * FROM managers WHERE password LIKE '$2%') as all_bcrypt;"

# 5. If issues, restore
& "C:\xampp\mysql\bin\mysql.exe" -u root < backup.sql
```

## Changelog

### Migration Version History

- **004_upgrade_passwords_production.py** (2026-04-05)
  - Production-ready migration script
  - Full transaction support
  - Detailed error handling
  - Environment variable configuration

- **003_hash_existing_passwords.py** (2026-04-05)
  - Initial attempt
  - Encountered database read-only issues
  
- **002_expand_auth_columns_for_bcrypt.sql** (Earlier)
  - Schema migration to expand password columns to VARCHAR(255)
  - Supports bcrypt hash length (~60 chars)

## Git Commit Message

```
feat: migrate all plaintext passwords to bcrypt hashes

- Add production-ready migration script (004_upgrade_passwords_production.py)
- Support environment variable configuration for database connection
- Implement idempotent migration (safe to run multiple times)
- Add detailed logging and verification reporting
- Maintain backward compatibility: auto-upgrade on login
- Document bcrypt security benefits and implementation details
- Include troubleshooting guide for common issues

This migration secures all user accounts (tutors, students, managers) by:
1. Detecting plaintext passwords
2. Hashing each with bcrypt (rounds=10)
3. Atomically updating database per table
4. Verifying results before completion
5. Skipping already-hashed passwords

New registrations already use bcrypt by default (models.py).
Existing plaintext passwords auto-upgrade on next login.

Security Impact:
- Database compromise no longer exposes user passwords  
- Each password hashed with unique salt
- Bcrypt's tunable cost factor prevents brute force
- Backward compatible with existing accounts

Fixes: Security issue with plaintext password storage
Depends on: bcrypt library already in requirements.txt
```

## References

- [Bcrypt Security Analysis](https://en.wikipedia.org/wiki/Bcrypt)
- [OWASP Password Storage Recommendations](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [Python bcrypt Documentation](https://github.com/pyca/bcrypt)
- ProMetric `models.py` - See `_hash_secret()`, `_verify_secret()`, `_maybe_upgrade_password_hash()`
