import os
import sys
import subprocess
import mysql.connector
import bcrypt
import json
from datetime import datetime, timedelta, date
import calendar
import os as _os

# DB connect helper

def connect_db():
    """Return DB connection. Uses a short timeout to fail fast if MySQL is down."""
    return mysql.connector.connect(
        host=os.getenv("PROMETRIC_DB_HOST", "localhost"),
        user=os.getenv("PROMETRIC_DB_USER", "root"),
        password=os.getenv("PROMETRIC_DB_PASSWORD", ""),
        database=os.getenv("PROMETRIC_DB_NAME", "prometricdb"),
        port=int(os.getenv("PROMETRIC_DB_PORT", "3306")),
        connection_timeout=3
    )


def _smooth_close(root, delay_ms=70):
    """Best-effort close that avoids abrupt flicker between windows."""
    if root is None:
        return
    try:
        root.update_idletasks()
        root.withdraw()
    except Exception:
        pass
    try:
        root.after(delay_ms, root.destroy)
    except Exception:
        try:
            root.destroy()
        except Exception:
            pass


def _launch_script(script_name, args=None, root=None):
    dashboard_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Views', script_name))
    cmd = [sys.executable, dashboard_path]
    if args:
        cmd.extend([str(a) for a in args])
    subprocess.Popen(cmd)
    _smooth_close(root)


def launch_script(script_name, args=None, root=None):
    """Public wrapper for smooth script transitions from other view modules."""
    _launch_script(script_name, args=args, root=root)


def _to_text(value):
    if value is None:
        return ""
    return str(value)


def _normalize_optional_text(value):
    text = _to_text(value).strip()
    return text if text else None


def _normalize_security_answer(value):
    text = _to_text(value).strip().lower()
    return text if text else None


def _looks_like_bcrypt_hash(secret):
    value = _to_text(secret)
    return value.startswith("$2a$") or value.startswith("$2b$") or value.startswith("$2y$")


def _hash_secret(secret):
    raw = _to_text(secret).strip()
    if not raw:
        return None
    return bcrypt.hashpw(raw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_secret(plain_text, stored_secret):
    plain = _to_text(plain_text).strip()
    stored = _to_text(stored_secret).strip()
    if not plain or not stored:
        return False

    if _looks_like_bcrypt_hash(stored):
        try:
            return bcrypt.checkpw(plain.encode("utf-8"), stored.encode("utf-8"))
        except ValueError:
            return False

    return stored == plain


def _maybe_upgrade_password_hash(cursor, table, id_col, id_value, pwd_col, input_password, stored_password):
    if not _verify_secret(input_password, stored_password):
        return False

    # Seamless migration path: successful legacy plaintext login is upgraded to bcrypt.
    if not _looks_like_bcrypt_hash(stored_password):
        new_hash = _hash_secret(input_password)
        if new_hash:
            sql = f"UPDATE {table} SET {pwd_col} = %s WHERE {id_col} = %s"
            cursor.execute(sql, (new_hash, id_value))
    return True


def _get_table_columns(cursor, table_name):
    """Return lowercase column names for a table without INFORMATION_SCHEMA usage."""
    meta_conn = None
    meta_cursor = None
    try:
        # Use a separate connection so metadata lookups never poison active app queries.
        meta_conn = connect_db()
        meta_cursor = meta_conn.cursor()
        meta_cursor.execute(f"SHOW COLUMNS FROM `{table_name}`")
        rows = meta_cursor.fetchall() or []
        cols = set()
        for row in rows:
            # SHOW COLUMNS returns tuples: (Field, Type, Null, Key, Default, Extra)
            if row and row[0]:
                cols.add(str(row[0]).lower())
        return cols
    except Exception:
        # If metadata access is unavailable, fail soft and let callers fall back.
        return set()
    finally:
        if meta_cursor:
            try:
                meta_cursor.close()
            except Exception:
                pass
        if meta_conn:
            try:
                meta_conn.close()
            except Exception:
                pass


def _append_offline_feedback(entry):
    """Persist feedback locally when the database is read-only or unavailable."""
    cache_path = os.path.join(os.path.dirname(__file__), "feedback_cache.json")
    try:
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as handle:
                items = json.load(handle)
                if not isinstance(items, list):
                    items = []
        else:
            items = []
    except Exception:
        items = []

    items.append(entry)
    with open(cache_path, "w", encoding="utf-8") as handle:
        json.dump(items, handle, indent=2, default=str)


def _coerce_datetime(value):
    """Accept datetime objects or common string formats and return a datetime."""
    if value is None:
        return datetime.now()
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S.%f"):
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                pass
    raise ValueError(f"Invalid submitted_on value: {value!r}")

# Employee helpers

def register_employee(data):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        # support optional security question/answer
        sql = """
            INSERT INTO employee_personal
            (email_id, Name, tutored_subject, center, date_joined, password, role, security_question, security_answer)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        sec_q = data.get("security_question")
        sec_a = data.get("security_answer")
        sec_answer = _hash_secret(_normalize_security_answer(sec_a))
        pwd_hash = _hash_secret(data.get("password"))
        values = (
            data["email"],
            data["full_name"],
            data.get("tutored_subject"),
            data.get("center"),
            data.get("date_joined"),
            pwd_hash,
            data.get("role"),
            _normalize_optional_text(sec_q),
            sec_answer
        )
        cursor.execute(sql, values)
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        print("Registration Error:", e)
        return None
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def login_employee(email_id, password):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT employee_id, password FROM employee_personal WHERE email_id = %s",
            (email_id,)
        )
        result = cursor.fetchone()
        if not result:
            return None

        employee_id, stored_password = result
        if _maybe_upgrade_password_hash(cursor, "employee_personal", "employee_id", employee_id, "password", password, stored_password):
            conn.commit()
            return employee_id
        return None
    except Exception as e:
        print("login_employee error:", e)
        return None
    finally:
        if cursor: cursor.close()
        if conn: conn.close()
def get_employee_id_by_email(email):
    # return id for an email
    conn = connect_db()
    cursor = conn.cursor()
    query = "SELECT employee_id FROM employee_personal WHERE email_id = %s"
    cursor.execute(query, (email,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

def get_employee_id_by_name(name):
    # lookup id by name
    conn = connect_db()
    cursor = conn.cursor()
    query = "SELECT employee_id FROM employee_personal WHERE name = %s"
    cursor.execute(query, (name,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

def get_employee_details(emp_id):
    # name, role
    conn = connect_db()
    cursor = conn.cursor()
    sql = "SELECT Name, role FROM employee_personal WHERE employee_id = %s"
    cursor.execute(sql, (emp_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def get_employee_overall_rating(employee_id):
    """Return employee overall rating from the best available source."""
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)

        ratings_cols = _get_table_columns(cursor, "ratings")
        score_col = None
        for candidate in ("final_score", "student_feedback", "rating"):
            if candidate in ratings_cols:
                score_col = candidate
                break

        if score_col:
            cursor.execute(
                f"SELECT ROUND(AVG({score_col}), 2) AS avg_score FROM ratings WHERE employee_id = %s",
                (employee_id,)
            )
            row = cursor.fetchone() or {}
            if row.get("avg_score") is not None:
                return float(row["avg_score"])

        sf_cols = _get_table_columns(cursor, "student_feedback")
        if "rating" in sf_cols:
            cursor.execute(
                "SELECT ROUND(AVG(rating), 2) AS avg_score FROM student_feedback WHERE employee_id = %s",
                (employee_id,)
            )
            row = cursor.fetchone() or {}
            if row.get("avg_score") is not None:
                return float(row["avg_score"])

        return 0.0
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_employee_task_efficiency(employee_id):
    # avg task efficiency
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ROUND(AVG(task_efficiency), 2)
            FROM student_feedback
            WHERE employee_id = %s
        """, (employee_id,))
        result = cursor.fetchone()
        return result[0] if result and result[0] else 0.0
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_employee_review_months(emp_id):
    # months with feedback: include ratings + student_feedback (supports both schema variants)
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)

        month_values = set()

        ratings_cols = _get_table_columns(cursor, "ratings")
        if {"month", "year"}.issubset(ratings_cols):
            cursor.execute(
                "SELECT DISTINCT year, month FROM ratings WHERE employee_id = %s",
                (emp_id,)
            )
            for row in cursor.fetchall():
                y = row.get("year")
                m = row.get("month")
                if y and m:
                    month_values.add(f"{int(y):04d}-{int(m):02d}")
        elif "submitted_on" in ratings_cols:
            cursor.execute(
                "SELECT DISTINCT DATE_FORMAT(submitted_on, '%Y-%m') AS ym FROM ratings WHERE employee_id = %s",
                (emp_id,)
            )
            for row in cursor.fetchall():
                ym = row.get("ym")
                if ym:
                    month_values.add(ym)

        sf_cols = _get_table_columns(cursor, "student_feedback")
        sf_date_col = "submitted_on" if "submitted_on" in sf_cols else ("date_submitted" if "date_submitted" in sf_cols else None)
        if sf_date_col:
            cursor.execute(
                f"SELECT DISTINCT DATE_FORMAT({sf_date_col}, '%Y-%m') AS ym FROM student_feedback WHERE employee_id = %s",
                (emp_id,)
            )
            for row in cursor.fetchall():
                ym = row.get("ym")
                if ym:
                    month_values.add(ym)

        return sorted(month_values, reverse=True)
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def get_employee_rating_by_month(emp_id, month_str):
    # average metrics for a month; falls back cleanly for simplified schemas
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)

        ratings_cols = _get_table_columns(cursor, "ratings")
        has_ratings_date = "submitted_on" in ratings_cols
        has_ratings_month_year = {"month", "year"}.issubset(ratings_cols)

        metric_keys = [
            "student_feedback",
            "task_efficiency",
            "engagement_level",
            "use_of_examples",
            "adaptability",
            "after_class_responsiveness",
            "confidence_boost",
            "final_score",
        ]

        if all(k in ratings_cols for k in metric_keys) and has_ratings_date:
            cursor.execute(
                """
                SELECT
                    AVG(student_feedback) AS student_feedback,
                    AVG(task_efficiency) AS task_efficiency,
                    AVG(engagement_level) AS engagement_level,
                    AVG(use_of_examples) AS use_of_examples,
                    AVG(adaptability) AS adaptability,
                    AVG(after_class_responsiveness) AS after_class_responsiveness,
                    AVG(confidence_boost) AS confidence_boost,
                    AVG(final_score) AS final_score
                FROM ratings
                WHERE employee_id = %s
                  AND DATE_FORMAT(submitted_on, '%Y-%m') = %s
                """,
                (emp_id, month_str)
            )
            row = cursor.fetchone() or {}
            return tuple(row.get(k) for k in metric_keys)

        # simplified ratings schema: expose available avg rating in first and last slots
        if "rating" in ratings_cols and (has_ratings_date or has_ratings_month_year):
            if has_ratings_month_year:
                try:
                    year_value, month_value = month_str.split("-", 1)
                    month_value = int(month_value)
                    year_value = int(year_value)
                except Exception:
                    return (None, None, None, None, None, None, None, None)
                cursor.execute(
                    "SELECT AVG(rating) AS avg_rating FROM ratings WHERE employee_id = %s AND month = %s AND year = %s",
                    (emp_id, month_value, year_value)
                )
            else:
                cursor.execute(
                    "SELECT AVG(rating) AS avg_rating FROM ratings WHERE employee_id = %s AND DATE_FORMAT(submitted_on, '%Y-%m') = %s",
                    (emp_id, month_str)
                )
            row = cursor.fetchone() or {}
            avg_rating = row.get("avg_rating")
            return (avg_rating, None, None, None, None, None, None, avg_rating)

        return (None, None, None, None, None, None, None, None)
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_all_student_feedback_for_employee(employee_id):
    # fetch all student_feedback rows for employee
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT rating, task_efficiency, comment, submitted_on
            FROM student_feedback
            WHERE employee_id = %s
        """, (employee_id,))
        return cursor.fetchall()
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def insert_default_ratings(employee_id, session_id, role):
    # create starter ratings for new employee (skip managers)
    conn, cursor = None, None
    try:
        if role.lower() == "manager":
            return True

        conn = connect_db()
        cursor = conn.cursor()

        student_feedback = 7.5
        peer_review = 8.0
        task_efficiency = 7.0
        attendance = 8.0
        upskilling = 7.5
        final_score = round((student_feedback + peer_review + task_efficiency + attendance + upskilling) / 5, 2)

        sql = """
            INSERT INTO ratings
            (employee_id, manager_id, session_id,
             student_feedback, peer_review, task_efficiency,
             attendance, upskilling, final_score, comments, submitted_on)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
        """
        values = (
            employee_id,
            1,
            session_id,
            student_feedback,
            peer_review,
            task_efficiency,
            attendance,
            upskilling,
            final_score,
            "Initial auto-generated rating"
        )
        cursor.execute(sql, values)
        conn.commit()
        return True
    except Exception as e:
        print("Error inserting default ratings:", e)
        return False
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def create_review_session(employee_id):
    # insert a 30-day review session
    try:
        conn = connect_db()
        cursor = conn.cursor()
        today = date.today()
        end_date = today + timedelta(days=30)

        sql = """
            INSERT INTO review_sessions (start_date, end_date, is_active)
            VALUES (%s, %s, %s)
        """
        cursor.execute(sql, (
            today.strftime("%Y-%m-%d"),
            end_date.strftime("%Y-%m-%d"),
            1
        ))
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        print("Error creating review session:", e)
        return None
    finally:
        cursor.close()
        conn.close()
        
def launch_employee_registration(root):
    # open employee registration
    _launch_script('employee_registration.py', root=root)

def launch_employee_login(root):
    # open employee login
    _launch_script('employee_login.py', root=root)
    
def launch_employee_dashboard(email_id, root=None):
    # launch employee dashboard with id
    emp_id = get_employee_id_by_email(email_id)
    print("Launching dashboard for employee_id:", emp_id)
    _launch_script('employee_dashboard.py', args=[emp_id], root=root)


def launch_employee_dashboard_by_id(emp_id, root=None):
    # launch employee dashboard directly with known id from successful login
    _launch_script('employee_dashboard.py', args=[emp_id], root=root)


def launch_student_dashboard_by_id(student_id, root=None):
    # launch student dashboard directly with known id from successful login
    _launch_script('student_dashboard.py', args=[student_id], root=root)
    
# ==================================================
# STUDENT FUNCTIONS
# ==================================================

def register_student(data):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        sql = """
            INSERT INTO student (name, email, phone, course, center, password, security_question, security_answer)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        sec_q = data.get("security_question")
        sec_a = data.get("security_answer")
        sec_answer = _hash_secret(_normalize_security_answer(sec_a))
        pwd_hash = _hash_secret(data.get("password"))
        values = (
            data["full_name"], data["email"], data.get("phone"),
            data.get("course"), data.get("center"), pwd_hash,
            _normalize_optional_text(sec_q), sec_answer
        )
        cursor.execute(sql, values)
        conn.commit()
        return True
    except Exception as e:
        print("Student Registration Error:", e)
        return False
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def login_student(email, password):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT student_id, password FROM student WHERE email = %s",
            (email,)
        )
        result = cursor.fetchone()
        if not result:
            return None

        student_id, stored_password = result
        if _maybe_upgrade_password_hash(cursor, "student", "student_id", student_id, "password", password, stored_password):
            conn.commit()
            return email
        return None
    except Exception as e:
        print("Student Login Error:", e)
        return None
    finally:
        if cursor: cursor.close()
        if conn: conn.close()
        
def get_student_dashboard_data(student_id):
    """
    Returns:
      {
        "name": ...,
        "course": ...,
        "pending_count": int,    # pending for current month
        "completed_count": int,  # completed this month
        "tutors": [names]        # tutors not yet rated this month
      }
    """
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)

        # get student basic info (required)
        cursor.execute("SELECT name, course FROM student WHERE student_id = %s", (student_id,))
        student = cursor.fetchone()
        if not student:
            return None

        today = datetime.today()
        current_month = today.month
        current_year = today.year

        # Use ratings as the monthly source of truth. A tutor rated this month
        # stays hidden until the next month automatically.
        cursor.execute(
            "SELECT DISTINCT employee_id FROM ratings WHERE student_id = %s AND month = %s AND year = %s",
            (student_id, current_month, current_year)
        )
        rated_ids = {row["employee_id"] for row in cursor.fetchall()}
        cursor.execute(
            "SELECT COUNT(*) AS completed FROM ratings WHERE student_id = %s AND month = %s AND year = %s",
            (student_id, current_month, current_year)
        )
        completed = int((cursor.fetchone() or {}).get("completed") or 0)

        # build list of tutors that match student's course and are not yet rated this month
        course_list = [c.strip() for c in (student["course"] or "").split(",") if c.strip()]
        tutors = []

        if course_list:
            try:
                where_clause = ' OR '.join(['LOWER(ep.tutored_subject) LIKE %s' for _ in course_list])
                params = [f"%{c.lower()}%" for c in course_list]
                cursor.execute(f"""
                    SELECT DISTINCT ep.employee_id, ep.Name, ep.tutored_subject
                    FROM employee_personal ep
                    WHERE ({where_clause})
                    ORDER BY ep.Name
                """, tuple(params))
                rows = cursor.fetchall()
                for row in rows:
                    emp_id = row["employee_id"]
                    name = row["Name"]
                    subject = (row.get("tutored_subject") or "").strip()
                    if emp_id not in rated_ids:
                        tutors.append(f"{name} ({subject})" if subject else name)
            except Exception as e:
                print("Dashboard tutor query warning:", e)

        pending = max(len(tutors), 0)

        return {
            "name": student["name"],
            "course": student["course"],
            "pending_count": pending,
            "completed_count": completed,
            "tutors": tutors
        }
    except Exception as e:
        print("Dashboard data error:", e)
        return None
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_completed_count(student_id):
    conn = connect_db()
    cursor = conn.cursor()
    query = """
        SELECT COUNT(*)
        FROM ratings
        WHERE student_id = %s
        AND month = MONTH(CURRENT_DATE())
        AND year = YEAR(CURRENT_DATE())
    """
    cursor.execute(query, (student_id,))
    count = cursor.fetchone()[0]
    conn.close()
    return count

def submit_rating(student_id, employee_id, rating, comment, task_efficiency):
    """Insert a student rating into the database."""
    conn = connect_db()
    cursor = conn.cursor()

    try:
        query = """
            INSERT INTO student_feedback (
                student_id,
                employee_id,
                rating,
                comment,
                submitted_on,
                task_efficiency
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (
            student_id,
            employee_id,
            rating,
            comment,
            datetime.now(),
            task_efficiency
        ))
        conn.commit()
    except Exception as e:
        print(f"Error inserting rating: {e}")
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()
        
def get_student_id_by_email(email):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT student_id FROM student WHERE email = %s",
            (email,)
        )
        result = cursor.fetchone()
        return result[0] if result else None
    except Exception as e:
        print("get_student_id_by_email error:", e)
        return None
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_student_details(student_id):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name, course FROM student WHERE student_id = %s",
            (student_id,)
        )
        return cursor.fetchone()
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_student_courses(student_id):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT course FROM student WHERE student_id = %s",
            (student_id,)
        )
        result = cursor.fetchone()
        if result and result[0]:
            return [c.strip().lower() for c in result[0].split(",")]
        return []
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_total_tutors_for_student(student_id):
    conn, cursor = None, None
    try:
        student_subjects = get_student_courses(student_id)
        if not student_subjects:
            return 0

        conn = connect_db()
        cursor = conn.cursor()

        like_clauses = " OR ".join(["LOWER(tutored_subject) LIKE %s" for _ in student_subjects])
        query = f"""
            SELECT COUNT(*) 
            FROM employee_personal
            WHERE {like_clauses}
        """
        params = [f"%{sub}%" for sub in student_subjects]

        cursor.execute(query, tuple(params))
        return cursor.fetchone()[0]
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_pending_tutor_list(student_id, return_all=False):
    conn = None
    cursor = None
    try:
        student_subjects = get_student_courses(student_id)
        if not student_subjects:
            return []

        conn = connect_db()
        cursor = conn.cursor(dictionary=True)

        # all employees matching any subject
        like_clauses = " OR ".join(["LOWER(tutored_subject) LIKE %s" for _ in student_subjects])
        params = tuple([f"%{s}%" for s in student_subjects])
        cursor.execute(f"""
            SELECT employee_id, Name, tutored_subject
            FROM employee_personal
            WHERE {like_clauses}
            ORDER BY Name
        """, params)
        all_employees = cursor.fetchall()

        # find employee_ids rated by this student THIS MONTH
        cursor.execute("""
            SELECT DISTINCT employee_id
            FROM ratings
            WHERE student_id = %s
              AND month = MONTH(CURRENT_DATE())
              AND year = YEAR(CURRENT_DATE())
        """, (student_id,))
        rated_ids = set(row["employee_id"] for row in cursor.fetchall())

        filtered = []
        for row in all_employees:
            emp_id = row["employee_id"]
            name = row["Name"]
            if return_all or emp_id not in rated_ids:
                filtered.append((emp_id, name))

        return filtered
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def get_pending_tutors(student_id):
    conn = None
    cursor = None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT course FROM student WHERE student_id = %s", (student_id,))
        row = cursor.fetchone()
        if not row or not row.get('course'):
            return []

        # normalize course list and build LIKE params
        student_subjects = [c.strip() for c in row['course'].split(',') if c.strip()]
        if not student_subjects:
            return []

        like_clauses = " OR ".join(["LOWER(tutored_subject) LIKE %s" for _ in student_subjects])
        params = tuple([f"%{s.lower()}%" for s in student_subjects])

        cursor.execute(f"""
            SELECT employee_id, Name, tutored_subject
            FROM employee_personal
            WHERE {like_clauses}
            ORDER BY Name
        """, params)
        tutors = cursor.fetchall()

        # find employee_ids rated by this student THIS MONTH
        cursor.execute("""
            SELECT DISTINCT employee_id
            FROM ratings
            WHERE student_id = %s
              AND month = MONTH(CURRENT_DATE())
              AND year = YEAR(CURRENT_DATE())
        """, (student_id,))
        rated_ids = {r['employee_id'] for r in cursor.fetchall()}

        pending = []
        for t in tutors:
            if t['employee_id'] not in rated_ids:
                pending.append({'id': t['employee_id'], 'Name': t['Name'], 'tutored_subject': t.get('tutored_subject')})

        return pending
    except Exception as e:
        print("Error in get_pending_tutors:", e)
        return []
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def count_student_feedback(student_id):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM ratings WHERE student_id = %s AND month = MONTH(CURRENT_DATE()) AND year = YEAR(CURRENT_DATE())",
            (student_id,)
        )
        completed = cursor.fetchone()[0]

        total_tutors = get_total_tutors_for_student(student_id)
        pending = max(total_tutors - completed, 0)

        return total_tutors, pending, completed
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_student_feedbacks(emp_id):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)

        messages = []

        ratings_cols = _get_table_columns(cursor, "ratings")
        if "comments" in ratings_cols:
            cursor.execute(
                """
                SELECT comments AS msg
                FROM ratings
                WHERE employee_id = %s
                  AND comments IS NOT NULL
                  AND TRIM(comments) <> ''
                ORDER BY submitted_on DESC
                """,
                (emp_id,)
            )
            messages.extend(row["msg"] for row in cursor.fetchall() if row.get("msg"))

        sf_cols = _get_table_columns(cursor, "student_feedback")
        sf_comment_col = "comment" if "comment" in sf_cols else ("feedback" if "feedback" in sf_cols else None)
        sf_date_col = "submitted_on" if "submitted_on" in sf_cols else ("date_submitted" if "date_submitted" in sf_cols else None)
        if sf_comment_col:
            order_clause = f"ORDER BY {sf_date_col} DESC" if sf_date_col else ""
            cursor.execute(
                f"""
                SELECT {sf_comment_col} AS msg
                FROM student_feedback
                WHERE employee_id = %s
                  AND {sf_comment_col} IS NOT NULL
                  AND TRIM({sf_comment_col}) <> ''
                {order_clause}
                """,
                (emp_id,)
            )
            messages.extend(row["msg"] for row in cursor.fetchall() if row.get("msg"))

        # Keep newest-first style while removing duplicates preserving order.
        seen = set()
        deduped = []
        for m in messages:
            if m not in seen:
                deduped.append(m)
                seen.add(m)
        return deduped
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def launch_student_registration(root):
    _launch_script('student_registration.py', root=root)

def launch_student_login(root):
    _launch_script('student_login.py', root=root)

def launch_host(root=None):
    """Close current window (if provided) and open the main host/home screen.

    Accepts an optional `root` so callers don't have to pass the current Tk root
    (the back-button handler already destroys the top-level window).
    """
    _launch_script('host.py', root=root)

def make_back_button(parent, launcher_func, launcher_args=None, text='\u2190 Back'):
    """
    Create and return a small back button placed in the top-left corner of `parent`.

    - parent: a tkinter widget (Frame or root)
    - launcher_func: function in models.py that accepts the root and launches a target screen
    - launcher_args: tuple of args to pass to launcher_func (optional)
    - text: label for the button (default: '← Back')

    The button destroys the current root (if available via parent.winfo_toplevel()) and calls launcher_func.
    """
    import tkinter as tk

    def on_back():
        try:
            root = parent.winfo_toplevel()
        except Exception:
            root = None

        try:
            if launcher_args:
                launcher_func(*launcher_args)
            else:
                # Prefer passing current root for smooth close/open behavior.
                launcher_func(root)
        except TypeError:
            try:
                launcher_func()
            except Exception as e:
                print('make_back_button launch error:', e)
        except Exception as e:
            print('make_back_button launch error:', e)

    btn = tk.Button(parent, text=text, font=("Arial", 10), bg="white", bd=0, fg="#0b5394", activebackground="white", command=on_back)
    # place so it looks like a corner control; caller can reposition if needed
    try:
        btn.place(x=10, y=10)
    except Exception:
        pass
    return btn
# ==================================================
# MANAGER FUNCTIONS
# ==================================================
def register_manager(data):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        sql = """
            INSERT INTO managers (email_id, name, tutored_subject, center, password, security_question, security_answer)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        sec_q = data.get("security_question")
        sec_a = data.get("security_answer")
        sec_answer = _hash_secret(_normalize_security_answer(sec_a))
        pwd_hash = _hash_secret(data.get("password"))
        cursor.execute(sql, (
            data["email"],
            data["full_name"],
            data.get("tutored_subject"),   # might be empty
            data.get("center"),
            pwd_hash,
            _normalize_optional_text(sec_q),
            sec_answer
        ))
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        print("Manager registration error:", e)
        return None
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def login_manager(email_id, password):
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, Password FROM managers WHERE email_id = %s",
            (email_id,)
        )
        result = cursor.fetchone()
        if not result:
            return None

        manager_id, stored_password = result
        if _maybe_upgrade_password_hash(cursor, "managers", "id", manager_id, "Password", password, stored_password):
            conn.commit()
            return manager_id
        return None
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def get_manager_details(manager_id):
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM managers WHERE email_id = %s",
            (manager_id,)
        )
        result = cursor.fetchone()
        return result[0] if result else "Unknown"
    except Exception as e:
        print("Error fetching manager:", e)
        return "Unknown"
    finally:
        if cursor: cursor.close()
        if conn: conn.close()
        
def get_all_employee_feedbacks():
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT employee_id, Name, tutored_subject FROM employee_personal ORDER BY Name"
        )
        employees = cursor.fetchall()
        emp_map = {
            row["employee_id"]: {
                "name": row.get("Name"),
                "subject": row.get("tutored_subject"),
                "items": [],
            }
            for row in employees
        }

        ratings_cols = _get_table_columns(cursor, "ratings")
        ratings_score_col = None
        for candidate in ("student_feedback", "rating", "final_score"):
            if candidate in ratings_cols:
                ratings_score_col = candidate
                break
        ratings_comment_col = "comments" if "comments" in ratings_cols else None

        if ratings_score_col or ratings_comment_col:
            try:
                score_expr = ratings_score_col if ratings_score_col else "NULL"
                comment_expr = ratings_comment_col if ratings_comment_col else "NULL"
                cursor.execute(
                    f"SELECT employee_id, {score_expr} AS score, {comment_expr} AS msg FROM ratings"
                )
                for row in cursor.fetchall():
                    emp_id = row.get("employee_id")
                    if emp_id in emp_map:
                        emp_map[emp_id]["items"].append((row.get("score"), row.get("msg")))
            except Exception as e:
                print("ratings feedback fetch warning:", e)

        sf_cols = _get_table_columns(cursor, "student_feedback")
        sf_score_col = "rating" if "rating" in sf_cols else None
        sf_comment_col = "comment" if "comment" in sf_cols else ("feedback" if "feedback" in sf_cols else None)

        if sf_score_col or sf_comment_col:
            try:
                score_expr = sf_score_col if sf_score_col else "NULL"
                comment_expr = sf_comment_col if sf_comment_col else "NULL"
                cursor.execute(
                    f"SELECT employee_id, {score_expr} AS score, {comment_expr} AS msg FROM student_feedback"
                )
                for row in cursor.fetchall():
                    emp_id = row.get("employee_id")
                    if emp_id in emp_map:
                        emp_map[emp_id]["items"].append((row.get("score"), row.get("msg")))
            except Exception as e:
                print("student_feedback fetch warning:", e)

        out = []
        for row in employees:
            emp_id = row["employee_id"]
            name = row.get("Name")
            subject = row.get("tutored_subject")
            items = emp_map[emp_id]["items"]
            if not items:
                out.append((emp_id, name, subject, None, None))
                continue
            for score, msg in items:
                out.append((emp_id, name, subject, score, msg))

        return out
    finally:
        if cursor: cursor.close()
        if conn: conn.close()
        
def launch_manager_login(root):
    _launch_script('manager_login.py', root=root)

        
def launch_manager_dashboard(root):
    _launch_script('manager_dashboard.py', root=root)

def get_total_employees():
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM employee_personal")
        return cursor.fetchone()[0]
    except:
        return 0
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_total_student():
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM student")
        return cursor.fetchone()[0]
    except:
        return 0
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def get_employee_leaderboard():
    conn = None
    cursor = None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT employee_id, Name FROM employee_personal")
        employees = cursor.fetchall()

        ratings_cols = _get_table_columns(cursor, "ratings")
        score_col = None
        for candidate in ("final_score", "student_feedback", "rating"):
            if candidate in ratings_cols:
                score_col = candidate
                break

        score_by_emp = {}
        if score_col:
            try:
                cursor.execute(
                    f"SELECT employee_id, ROUND(AVG({score_col}), 2) AS avg_rating FROM ratings GROUP BY employee_id"
                )
                score_by_emp = {
                    row["employee_id"]: row.get("avg_rating")
                    for row in cursor.fetchall()
                }
            except Exception as e:
                print("leaderboard ratings fetch warning:", e)

        rows = [(row["Name"], score_by_emp.get(row["employee_id"])) for row in employees]
        rows.sort(key=lambda x: (x[1] is None, -(float(x[1]) if x[1] is not None else 0.0), str(x[0]).lower()))
        return rows
    except Exception as e:
        print("Error loading leaderboard:", e)
        return []
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

# ==================================================
# SHARED FUNCTIONS / UTILITIES
# ==================================================

def submit_student_feedback(data):
    """
    Insert a detailed ratings row (ratings table) AND a compact student_feedback row
    so dashboard logic that checks student_feedback continues to work.

    Expected keys in data:
      - employee_id (int)
      - student_id (int)    <-- MUST be provided
      - manager_id (int)
      - session_id (int)
      - student_feedback (float)         # overall rating given by student
      - task_efficiency (float)
      - engagement_level (float)
      - use_of_examples (float)
      - adaptability (float)
      - after_class_responsiveness (float)
      - confidence_boost (float)
      - comment (string)
      - submitted_on (datetime)  (optional; if missing will use NOW())
    """
    if "student_id" not in data:
        raise ValueError("submit_student_feedback requires 'student_id' in data")

    # Defensive validation: reject any rating outside the allowed 1..5 range.
    metric_keys = [
        "student_feedback",
        "task_efficiency",
        "engagement_level",
        "use_of_examples",
        "adaptability",
        "after_class_responsiveness",
        "confidence_boost",
    ]
    for key in metric_keys:
        val = data.get(key)
        if val is None:
            raise ValueError(f"Missing required rating field: {key}")
        try:
            score = float(val)
        except Exception:
            raise ValueError(f"Invalid numeric value for {key}: {val}")
        if score < 1 or score > 5:
            raise ValueError(f"{key} must be between 1 and 5")

    metric_values = [
        data.get("student_feedback", 0),
        data.get("task_efficiency", 0),
        data.get("engagement_level", 0),
        data.get("use_of_examples", 0),
        data.get("adaptability", 0),
        data.get("after_class_responsiveness", 0),
        data.get("confidence_boost", 0)
    ]
    valid_metrics = [v for v in metric_values if v is not None]
    overall_rating = round(sum(valid_metrics) / len(valid_metrics), 2) if valid_metrics else 0.0
    rating_value = int(round(float(data.get("student_feedback", overall_rating))))
    submitted_on = _coerce_datetime(data.get("submitted_on"))
    month_value = submitted_on.month
    year_value = submitted_on.year
    feedback_text = _to_text(data.get("comment")).strip()

    inserted_any = False
    conn = None
    cursor = None
    try:
        conn = connect_db()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO ratings (student_id, employee_id, rating, month, year) VALUES (%s, %s, %s, %s, %s)",
                (data["student_id"], data["employee_id"], rating_value, month_value, year_value)
            )
            conn.commit()
            inserted_any = True
        except Exception as e:
            print("ratings insert warning:", e)
            conn.rollback()

        try:
            cursor.execute(
                "INSERT INTO student_feedback (student_id, employee_id, feedback, date_submitted) VALUES (%s, %s, %s, %s)",
                (data["student_id"], data["employee_id"], feedback_text, submitted_on)
            )
            conn.commit()
            inserted_any = True
        except Exception as e:
            print("student_feedback insert warning:", e)
            conn.rollback()

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    if not inserted_any:
        _append_offline_feedback({
            "student_id": data["student_id"],
            "employee_id": data["employee_id"],
            "rating": rating_value,
            "comment": feedback_text,
            "submitted_on": submitted_on,
        })


def get_review_periods():
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT id, start_date, end_date, is_active
            FROM review_sessions
            ORDER BY start_date DESC
        """)
        rows = cursor.fetchall()
        return [(row["id"], row["start_date"]) for row in rows]
    finally:
        if cursor: cursor.close()
        if conn: conn.close()
        
# ---------------- REVIEW SESSION HELPERS ---------------- #

def ensure_review_sessions_exist():
    """
    Creates review periods from earliest feedback date up to current month.
    """
    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT MIN(submitted_on)
            FROM student_feedback
        """)
        result = cursor.fetchone()
        earliest_date = result[0]

        if not earliest_date:
            return

        current_month_start = datetime(earliest_date.year, earliest_date.month, 1)
        today = datetime.today()
        while current_month_start <= today:
            month_end_day = calendar.monthrange(current_month_start.year, current_month_start.month)[1]
            start_date = current_month_start.strftime("%Y-%m-%d")
            end_date = current_month_start.replace(day=month_end_day).strftime("%Y-%m-%d")

            cursor.execute("""
                SELECT COUNT(*) FROM review_sessions
                WHERE start_date = %s AND end_date = %s
            """, (start_date, end_date))
            count = cursor.fetchone()[0]

            if count == 0:
                cursor.execute("""
                    INSERT INTO review_sessions (start_date, end_date, is_active)
                    VALUES (%s, %s, %s)
                """, (start_date, end_date, 0))

            # Move to next month
            if current_month_start.month == 12:
                current_month_start = datetime(current_month_start.year + 1, 1, 1)
            else:
                current_month_start = datetime(
                    current_month_start.year, current_month_start.month + 1, 1
                )

        conn.commit()

    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def ensure_current_month_review_session():
    """
    Ensures a review session exists for the current month.
    """
    today = datetime.today()
    start_date = today.replace(day=1).strftime("%Y-%m-%d")
    end_day = calendar.monthrange(today.year, today.month)[1]
    end_date = today.replace(day=end_day).strftime("%Y-%m-%d")

    conn, cursor = None, None
    try:
        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*) FROM review_sessions
            WHERE start_date = %s AND end_date = %s
        """, (start_date, end_date))
        exists = cursor.fetchone()[0]

        if not exists:
            cursor.execute("""
                INSERT INTO review_sessions (start_date, end_date, is_active)
                VALUES (%s, %s, %s)
            """, (start_date, end_date, 1))
            conn.commit()
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def save_improvement_suggestion(name, email, message):
    conn = connect_db()
    cursor = conn.cursor()

    sql = """
        INSERT INTO improvements (name, email, message)
        VALUES (%s, %s, %s)
    """
    cursor.execute(sql, (name, email, message))
    conn.commit()
    conn.close()
    
def launch_suggest_improvement(root):
    _launch_script('suggest_improvement.py', root=root)


def verify_user_by_name_email(user_type, first_name, last_name, email):
    """Return tuple (user_id, table_name) if a user matches first+last+email (case-insensitive).
    user_type: 'student', 'employee', or 'manager' - selects table and id column.
    """
    table_map = {
        'student': ('student', 'student_id', ['name', 'email']),
        'employee': ('employee_personal', 'employee_id', ['Name', 'email_id']),
        'manager': ('managers', 'id', ['name', 'email_id'])
    }
    if user_type not in table_map:
        return None

    table, id_col, cols = table_map[user_type]
    # We'll match by splitting stored name into first/last and comparing case-insensitive
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    try:
        # normalize inputs
        email_l = email.strip().lower()
        first_l = first_name.strip().lower()
        last_l = last_name.strip().lower()

        # fetch candidates with matching email and include the security question
        sql = f"SELECT {id_col}, {cols[0]} as full_name, {cols[1]} as email, security_question FROM {table} WHERE LOWER({cols[1]}) = %s"
        cursor.execute(sql, (email_l,))
        for row in cursor.fetchall():
            uid = row[id_col]
            full = row.get('full_name') or ''
            parts = [p.strip().lower() for p in full.split() if p.strip()]
            # check first and last anywhere in the split parts
            if not parts:
                continue
            if first_l in parts and last_l in parts:
                # Return id, table and the stored security question (may be None)
                return (uid, table, row.get('security_question'))
        return None
    finally:
        cursor.close()
        conn.close()


def verify_security_answer(user_type, user_id, answer_plain):
    """Return True if the provided answer matches the stored security answer.

    Supports bcrypt hashes and upgrades legacy plaintext answers after successful verification.
    """
    table_map = {
        'student': ('student', 'student_id'),
        'employee': ('employee_personal', 'employee_id'),
        'manager': ('managers', 'id')
    }
    if user_type not in table_map:
        return False

    table, id_col = table_map[user_type]
    conn = None
    cursor = None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        sql = f"SELECT security_answer FROM {table} WHERE {id_col} = %s"
        cursor.execute(sql, (user_id,))
        row = cursor.fetchone()
        if not row or not row[0]:
            return False
        stored = row[0]

        normalized_answer = _normalize_security_answer(answer_plain)
        if not normalized_answer:
            return False

        if _looks_like_bcrypt_hash(stored):
            if not _verify_secret(normalized_answer, stored):
                return False
        else:
            if _to_text(stored).strip().lower() != normalized_answer:
                return False

        if not _looks_like_bcrypt_hash(stored):
            upgraded = _hash_secret(normalized_answer)
            if upgraded:
                update_sql = f"UPDATE {table} SET security_answer = %s WHERE {id_col} = %s"
                cursor.execute(update_sql, (upgraded, user_id))
                conn.commit()
        return True
    except Exception as e:
        print('verify_security_answer error:', e)
        return False
    finally:
        try:
            if cursor:
                cursor.close()
        except Exception:
            pass
        try:
            if conn:
                conn.close()
        except Exception:
            pass


def set_security_answer(user_type, user_id, question, answer_plain):
    """Set (or update) the security question and bcrypt-hashed answer for a user.

    Returns True on success, False on error.
    """
    table_map = {
        'student': ('student', 'student_id'),
        'employee': ('employee_personal', 'employee_id'),
        'manager': ('managers', 'id')
    }
    if user_type not in table_map:
        return False

    table, id_col = table_map[user_type]
    hashed_answer = _hash_secret(_normalize_security_answer(answer_plain))
    conn = None
    cursor = None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        sql = f"UPDATE {table} SET security_question = %s, security_answer = %s WHERE {id_col} = %s"
        cursor.execute(sql, (_normalize_optional_text(question), hashed_answer, user_id))
        conn.commit()
        return True
    except Exception as e:
        print('set_security_answer error:', e)
        try:
            if conn:
                conn.rollback()
        except Exception:
            pass
        return False
    finally:
        try:
            if cursor:
                cursor.close()
        except Exception:
            pass
        try:
            if conn:
                conn.close()
        except Exception:
            pass


def get_security_fields(user_type, user_id):
    """Return a tuple (security_question, security_answer) for the given user, or (None, None)."""
    table_map = {
        'student': ('student', 'student_id'),
        'employee': ('employee_personal', 'employee_id'),
        'manager': ('managers', 'id')
    }
    if user_type not in table_map:
        return (None, None)

    table, id_col = table_map[user_type]
    conn = None
    cursor = None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        sql = f"SELECT security_question, security_answer FROM {table} WHERE {id_col} = %s"
        cursor.execute(sql, (user_id,))
        row = cursor.fetchone()
        if not row:
            return (None, None)
        return (row[0], row[1])
    except Exception as e:
        print('get_security_fields error:', e)
        return (None, None)
    finally:
        try:
            if cursor:
                cursor.close()
        except Exception:
            pass
        try:
            if conn:
                conn.close()
        except Exception:
            pass


def update_password(user_type, user_id, new_password):
    """Update password for a user using bcrypt hash. Returns True on success."""
    table_map = {
        'student': ('student', 'student_id', 'password'),
        'employee': ('employee_personal', 'employee_id', 'password'),
        'manager': ('managers', 'id', 'Password')
    }
    if user_type not in table_map:
        return False

    table, id_col, pwd_col = table_map[user_type]
    pwd_hash = _hash_secret(new_password)
    if not pwd_hash:
        return False
    conn = connect_db()
    cursor = conn.cursor()
    try:
        sql = f"UPDATE {table} SET {pwd_col} = %s WHERE {id_col} = %s"
        cursor.execute(sql, (pwd_hash, user_id))
        conn.commit()
        return True
    except Exception as e:
        print('update_password error:', e)
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()


def launch_forgot_password(root):
    _launch_script('forgot_password.py', root=root)