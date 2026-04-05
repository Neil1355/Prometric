"""
Initialize ProMetric database with test data.
Creates all tables and populates with sample data for testing.
"""

import mysql.connector
import time

DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '',
}

def init_database():
    """Create database and all tables with test data."""
    
    try:
        # Connect to MySQL (without database selected)
        print("Connecting to MySQL...")
        conn = mysql.connector.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        cursor = conn.cursor()
        
        # Create database
        print("Creating database...")
        cursor.execute("DROP DATABASE IF EXISTS prometricdb")
        cursor.execute("CREATE DATABASE IF NOT EXISTS prometricdb")
        cursor.execute("USE prometricdb")
        
        # Create employee table
        print("Creating employee_personal table...")
        cursor.execute("""
            CREATE TABLE employee_personal (
                employee_id INT PRIMARY KEY AUTO_INCREMENT,
                email_id VARCHAR(50) UNIQUE,
                Name VARCHAR(100),
                tutored_subject VARCHAR(50),
                center VARCHAR(50),
                date_joined DATE,
                password VARCHAR(255),
                role VARCHAR(100),
                security_question VARCHAR(255),
                security_answer VARCHAR(255)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        
        # Create student table  
        print("Creating student table...")
        cursor.execute("""
            CREATE TABLE student (
                student_id INT PRIMARY KEY AUTO_INCREMENT,
                name VARCHAR(50),
                email VARCHAR(50) UNIQUE,
                phone VARCHAR(15),
                course VARCHAR(255),
                center VARCHAR(50),
                password VARCHAR(255),
                security_question VARCHAR(255),
                security_answer VARCHAR(255)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        
        # Create managers table
        print("Creating managers table...")
        cursor.execute("""
            CREATE TABLE managers (
                id INT PRIMARY KEY AUTO_INCREMENT,
                email_id VARCHAR(50) UNIQUE,
                name VARCHAR(50),
                tutored_subject VARCHAR(100),
                center VARCHAR(50),
                password VARCHAR(255),
                security_question VARCHAR(255),
                security_answer VARCHAR(255)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        
        # Create ratings table
        print("Creating ratings table...")
        cursor.execute("""
            CREATE TABLE ratings (
                rating_id INT PRIMARY KEY AUTO_INCREMENT,
                student_id INT,
                employee_id INT,
                rating INT,
                month INT,
                year INT,
                FOREIGN KEY (student_id) REFERENCES student(student_id),
                FOREIGN KEY (employee_id) REFERENCES employee_personal(employee_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        
        # Create review sessions table
        print("Creating review_sessions table...")
        cursor.execute("""
            CREATE TABLE review_sessions (
                session_id INT PRIMARY KEY AUTO_INCREMENT,
                student_id INT,
                employee_id INT,
                date DATE,
                duration INT,
                FOREIGN KEY (student_id) REFERENCES student(student_id),
                FOREIGN KEY (employee_id) REFERENCES employee_personal(employee_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        
        # Create student feedback table
        print("Creating student_feedback table...")
        cursor.execute("""
            CREATE TABLE student_feedback (
                feedback_id INT PRIMARY KEY AUTO_INCREMENT,
                student_id INT,
                employee_id INT,
                feedback TEXT,
                date_submitted DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES student(student_id),
                FOREIGN KEY (employee_id) REFERENCES employee_personal(employee_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        
        # Create improvements table
        print("Creating improvements table...")
        cursor.execute("""
            CREATE TABLE improvements (
                id INT PRIMARY KEY AUTO_INCREMENT,
                name VARCHAR(100),
                email VARCHAR(100),
                message TEXT,
                submitted_on DATETIME DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        
        # Create kpi_categories table
        print("Creating kpi_categories table...")
        cursor.execute("""
            CREATE TABLE kpi_categories (
                id INT PRIMARY KEY AUTO_INCREMENT,
                name VARCHAR(50),
                weight_percent FLOAT,
                description TEXT
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        
        # Insert test data - Employees/Tutors
        print("\nInserting test data - Employees...")
        employees = [
            ('neilbarot5@gmail.com', 'Neil Barot', 'Python', 'ahmedabad', '2025-01-01', 'neil1234', 'Tutor', None, None),
            ('devamin1@gmail.com', 'Dev Amin', 'Maths', 'ahmedabad', '2025-01-01', 'dev1234', 'Tutor', None, None),
            ('hetpatel1@gmail.com', 'Het Patel', 'Java', 'Ahmedabad', '2025-01-01', 'het1234', 'Tutor', None, None),
            ('akshatshah1@gmail.com', 'Akshat shah', 'Biology', 'ahmedabad', '2025-01-01', 'akshat1234', 'Tutor', None, None),
            ('vedpatel1@gmail.com', 'Ved patel', 'Chemistry', 'ahmedabad', '2025-01-01', 'ved1234', 'Tutor', None, None),
            ('riapatel1@gmail.com', 'Ria Patel', 'Physics', 'AHmedabad', '2025-01-01', 'ria1234', 'Tutor', None, None),
        ]
        
        for email, name, subject, center, date, pwd, role, sq, sa in employees:
            cursor.execute("""
                INSERT INTO employee_personal (email_id, Name, tutored_subject, center, date_joined, password, role, security_question, security_answer)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (email, name, subject, center, date, pwd, role, sq, sa))
        
        # Insert test data - Students
        print("Inserting test data - Students...")
        students = [
            ('Nishi Barot', 'barotnishi9@gmail.com', '1234567890', 'Python, biology', 'Ahmedabad', 'nishi1234', None, None),
            ('Krish Barot', 'krishbarot13@gmail.com', '1234567890', 'Python', 'Ahmedabad', 'krish1234', None, None),
            ('Vansh Barot', 'vanshbarot08@gmail.com', '1234567890', 'Python, Maths', 'Ahmedabad', 'vansh1234', None, None),
            ('Kahan Javeri', 'kahanjaveri1@gmail.com', '1234567890', 'Java, chemistry', 'ahmedabad', 'kahan1234', None, None),
            ('Divy Brambhatt', 'divybrambhatt1@gmail.com', '1234567890', 'Python, Biology, Java', 'Surat', 'divy1234', None, None),
        ]
        
        for name, email, phone, course, center, pwd, sq, sa in students:
            cursor.execute("""
                INSERT INTO student (name, email, phone, course, center, password, security_question, security_answer)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (name, email, phone, course, center, pwd, sq, sa))
        
        # Insert test data - Managers
        print("Inserting test data - Managers...")
        cursor.execute("""
            INSERT INTO managers (email_id, name, tutored_subject, center, password, security_question, security_answer)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, ('hastikundaria05@gmail.com', 'Hasti Kundaria', '', 'ahmedabad', 'hasti1234', None, None))
        
        conn.commit()
        print("\n✅ Database initialized successfully!")
        print("\nTest Credentials:")
        print("  Tutor: neilbarot5@gmail.com / neil1234")
        print("  Student: barotnishi9@gmail.com / nishi1234")
        print("  Manager: hastikundaria05@gmail.com / hasti1234")
        
        cursor.close()
        conn.close()
        
    except mysql.connector.Error as err:
        print(f"\n❌ Database Error: {err}")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("ProMetric Database Initialization")
    print("=" * 50)
    time.sleep(2)  # Give MySQL time to start if just launched
    if init_database():
        print("\n✅ Ready to use! Start the app now.")
    else:
        print("\n❌ Initialization failed. Check MySQL is running.")
