# ProMetric

ProMetric is a desktop tutoring performance system built with Python, Tkinter, and MySQL. It supports student, tutor (employee), and manager workflows across registration, authentication, feedback collection, and dashboard reporting.

## Highlights

- Role-based desktop workflows for students, tutors, and managers
- Feedback and rating capture with dashboard visibility
- Bcrypt-based credential security
- Local-first architecture with MySQL persistence

## Technology

- Python 3.10+
- Tkinter
- MySQL / MariaDB
- Pillow
- bcrypt

## Security Posture

- Passwords are stored as bcrypt hashes
- Security answers are stored as bcrypt hashes
- Legacy plaintext credentials are upgraded to bcrypt after successful login/verification
- [Views/prometricdb.sql](Views/prometricdb.sql) is schema-only (no personal seed data)
- DB configuration supports environment variables:
	- `PROMETRIC_DB_HOST`
	- `PROMETRIC_DB_PORT`
	- `PROMETRIC_DB_USER`
	- `PROMETRIC_DB_PASSWORD`
	- `PROMETRIC_DB_NAME`

## Quick Start

1. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

3. Create database

```sql
CREATE DATABASE prometricdb;
```

4. Apply migrations

```powershell
mysql -u root -p prometricdb < migrations\001_add_security_q.sql
mysql -u root -p prometricdb < migrations\002_expand_auth_columns_for_bcrypt.sql
```

5. Launch app

```powershell
cd Views
python host.py
```

## Documentation

- [Deployment guide](docs/DEPLOYMENT.md)
- [Changelog](docs/CHANGELOG.md)
- [Views module guide](Views/README.md)

## Recruiter-Friendly Presentation

For strongest portfolio impact, pair the repository with:

- 60-120 second walkthrough video
- 3-5 screenshots (login, registration, dashboard, feedback)
- Optional packaged desktop build from `dist/ProMetric`
