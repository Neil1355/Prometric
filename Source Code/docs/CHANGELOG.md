# Changelog

## 2026-04-05
 Fixed employee login post-auth handoff to reliably open dashboard using the validated employee id.
 Updated forgot-password flow to allow direct password reset after identity verification when no security question is configured.
- Fixed student login handoff so dashboard launch happens before closing login window, with explicit error feedback on failures.
- Hardened student dashboard data loading to tolerate `student_feedback` schema differences (`submitted_on` vs `date_submitted`) and continue opening the dashboard on partial query failures.
- Updated dashboard card sizing on student, employee, and manager dashboards so the background image remains visible.
- Seeded test tutor accounts for all major subjects (Math, Science, English, History, Programming, Physics, Chemistry, Biology) and added a test manager account for QA flows.
- Improved forgot-password verification: if wrong account type is selected, the flow now auto-detects student/employee/manager by name+email and continues.
- Stabilized student dashboard tutor visibility by removing dependency on unstable `student_feedback` reads during initial dashboard load.
- Fixed student navigation so old windows close when opening dashboard/feedback (subprocess-based handoff).
- Fixed `Rate Selected Tutor` flow by preselecting a tutor and correctly parsing selected tutor labels.
- Updated student dashboard tutor labels to include subject in `Name (Subject)` format.
- Replaced seeded tutor placeholder names with realistic names while keeping password format `FirstName1234`.
- Fixed feedback submit flow runtime error by importing `subprocess` and surfacing backend submit exceptions in UI.
- Enforced server-side rating validation to reject any metric outside the 1..5 range.
- Removed duplicate tutors for the same exact subject, keeping one tutor record per subject label.
- Smoothed screen transitions by routing major navigation flows through shared launch helpers that withdraw/close current windows gracefully before opening the next screen.
- Made feedback submission schema-aware so it only writes columns that exist in the live MySQL tables, preventing `manager_id` / `session_id` field errors.
- Added local offline feedback caching fallback so Submit Feedback succeeds even when the MySQL tables are currently read-only.
- Removed `innodb_force_recovery=6` from XAMPP `my.ini` and verified the server now starts writable (`innodb_force_recovery=0`, `innodb_read_only=OFF`).
- Verified `submit_student_feedback(...)` now succeeds against the live database with the UI string timestamp format.
- Switched monthly tutor exclusion to use the `ratings` table as the source of truth so a rated tutor disappears for the rest of the current month and returns next month.
- Made employee/manager dashboard feedback and leaderboard queries schema-aware so they work across both legacy and simplified `ratings` / `student_feedback` table shapes.
- Updated manager feedback popup formatting to display ratings/comments without assuming a fixed `/10` scale.
- Fixed leaderboard DB-error path to avoid `UnboundLocalError` when MySQL is temporarily unavailable.
- Cleaned student dashboard by removing an unused legacy class/snippet block and stale imports to reduce confusion and maintenance risk.
- Ignored and removed local `Views/feedback_cache.json` test artifact from source control.
- Added migration `migrations/002_expand_auth_columns_for_bcrypt.sql` to expand auth column lengths for hash storage.
