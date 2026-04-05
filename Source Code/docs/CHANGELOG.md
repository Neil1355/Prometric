# Changelog

## 2026-04-05
- Added bcrypt hashing for passwords and security answers in authentication and password reset flows.
- Added backward-compatible verification that upgrades legacy plaintext credentials to bcrypt after successful login or security-answer validation.
- Added migration `migrations/002_expand_auth_columns_for_bcrypt.sql` to expand auth column lengths for hash storage.
- Sanitized [Views/prometricdb.sql](../Views/prometricdb.sql) to schema-only content (removed inserted records and personal data).
- Replaced hardcoded local launch paths with portable relative launches.
- Added [.gitignore](../.gitignore) for environment, editor, and cache artifacts.
- Added `bcrypt` dependency in [requirements.txt](../requirements.txt).
- Added deployment runbook in [docs/DEPLOYMENT.md](DEPLOYMENT.md).
- Updated DB connection to support environment-variable configuration.
- Added GitHub Releases publishing and portfolio live-demo workflow guidance to [docs/DEPLOYMENT.md](DEPLOYMENT.md).
