# Deployment Guide

ProMetric is a desktop Tkinter application. Deployment means packaging and sharing a desktop build, not hosting a web server.

## 1. Prerequisites

- Windows build machine
- Python 3.10+
- MySQL / MariaDB
- Access to this repository

## 2. Install Dependencies

Run from repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller
```

## 3. Initialize Database

```sql
CREATE DATABASE prometricdb;
```

```powershell
mysql -u root -p prometricdb < migrations\001_add_security_q.sql
mysql -u root -p prometricdb < migrations\002_expand_auth_columns_for_bcrypt.sql
mysql -u root -p prometricdb < Views\prometricdb.sql
```

Optional runtime environment configuration:

```powershell
$env:PROMETRIC_DB_HOST = "localhost"
$env:PROMETRIC_DB_PORT = "3306"
$env:PROMETRIC_DB_USER = "root"
$env:PROMETRIC_DB_PASSWORD = ""
$env:PROMETRIC_DB_NAME = "prometricdb"
```

## 4. Build Desktop Release

```powershell
pyinstaller --noconfirm --windowed --name ProMetric --add-data "Views\*.jpg;Views" --add-data "Views\*.jpeg;Views" --add-data "Views\*.png;Views" Views\host.py
```

Build output:

- `dist\ProMetric\ProMetric.exe`

## 5. Pre-Release Validation

- Launch app from the packaged build
- Validate registration, login, forgot-password, and dashboard flows
- Confirm credentials are stored as hashes (not plaintext)
- Confirm SQL/docs contain no real personal data

## 6. Portfolio Release Package

Recommended public release assets:

- GitHub repository with updated README
- `docs/CHANGELOG.md`
- 60-120 second demo video
- 3-5 screenshots
- Optional zipped `dist/ProMetric` folder

## 7. Publish to GitHub Releases

1. Push your latest code to the default branch.
2. In GitHub, open your repository and click Releases.
3. Click Draft a new release.
4. Tag version example: `v1.0.0`.
5. Release title example: `ProMetric v1.0.0 - Desktop Portfolio Release`.
6. In release notes, summarize key features, stack, and security hardening.
7. Upload desktop artifacts:
	- `dist/ProMetric/` (folder contents if needed)
	- `dist/ProMetric-windows-x64.zip`
8. Publish release.

## 8. Add a Live Demo to Portfolio

For desktop apps, a "live demo" is best represented as a short hosted walkthrough video.

Suggested workflow:

1. Record a 60-120 second walkthrough (Loom, YouTube unlisted, or OBS).
2. Cover login, registration, dashboard, feedback, and forgot-password flow.
3. Add the video link in:
	- repository README
	- GitHub release notes
	- portfolio project card
	- resume project link section
4. Add 3-5 screenshots to the repository for quick visual scanning.

## 9. Production Hardening (Next Step)

- Use non-root DB credentials with least privilege
- Provide environment variables via a secure host/system profile
- Add installer/signing if distributing broadly
