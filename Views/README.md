# ProMetric Views Guide

This folder contains the desktop UI entry points and application model logic used by ProMetric.

## Local Run (PowerShell)

1. Create and activate environment (from project root)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r ..\requirements.txt
```

3. Create DB and run migrations

```sql
CREATE DATABASE prometricdb;
```

```powershell
mysql -u root -p prometricdb < ..\migrations\001_add_security_q.sql
mysql -u root -p prometricdb < ..\migrations\002_expand_auth_columns_for_bcrypt.sql
```

4. Start the app

```powershell
cd Views
python host.py
```

## DB Configuration

Defaults:

- host: `localhost`
- port: `3306`
- user: `root`
- password: empty
- database: `prometricdb`

Override with environment variables:

- `PROMETRIC_DB_HOST`
- `PROMETRIC_DB_PORT`
- `PROMETRIC_DB_USER`
- `PROMETRIC_DB_PASSWORD`
- `PROMETRIC_DB_NAME`

## Key Files

- `host.py`: Application start screen
- `models.py`: Database and shared workflow logic
- `student_*`: Student registration/login/dashboard
- `employee_*`: Employee registration/login/dashboard
- `manager_*`: Manager login/dashboard
- `forgot_password.py`: Account recovery flow
- `suggest_improvement.py`: Improvement submission flow

## Notes for Contributors

- This is a desktop application, not a web service.
- Auth now uses bcrypt for passwords and security answers.
- Use [../docs/DEPLOYMENT.md](../docs/DEPLOYMENT.md) for packaging instructions.