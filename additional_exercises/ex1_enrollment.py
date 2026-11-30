import sqlite3

DB_NAME = "enrollment.db"

STUDENTS = [
    "Anna Reyes", "Carlos Dela Cruz", "Mika Santos", "Renier Cajida",
    "Joshua Ramos", "Patricia Lim", "Miguel Torres", "Sofia Garcia",
    "Daniel Mendoza", "Bianca Flores",
]
COURSES = [
    ("ECE101", "Circuits 1"),
    ("ECE102", "Electronics 1"),
    ("CPE201", "Computer Programming"),
    ("MATH101", "Engineering Mathematics"),
    ("PHY101", "Physics for Engineers"),
]
ENROLLMENTS = [  # (student_id, course_id) - 16 entries
    (1, 1), (1, 2), (1, 3), (2, 1), (2, 4), (3, 3), (3, 5), (4, 1),
    (4, 3), (4, 4), (5, 2), (6, 5), (7, 1), (8, 3), (9, 4), (10, 2),
]


def connect():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def setup(conn):
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL UNIQUE
        )""")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            course_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL
        )""")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            PRIMARY KEY (student_id, course_id),
            FOREIGN KEY (student_id) REFERENCES students(student_id),
            FOREIGN KEY (course_id) REFERENCES courses(course_id)
        )""")
    if cur.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        cur.executemany("INSERT INTO students (full_name) VALUES (?)",
                        [(n,) for n in STUDENTS])
        cur.executemany("INSERT INTO courses (course_code, title) VALUES (?, ?)", COURSES)
        cur.executemany("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)",
                        ENROLLMENTS)
    conn.commit()


def find_student(conn, text):
    """Find a student by ID or by (part of) the full name."""
    text = text.strip()
    if text.isdigit():
        return conn.execute("SELECT student_id, full_name FROM students "
                            "WHERE student_id = ?", (int(text),)).fetchone()
    return conn.execute("SELECT student_id, full_name FROM students "
                        "WHERE full_name LIKE ?", ("%" + text + "%",)).fetchone()


def show_courses(conn):
    print("Available courses:")
    for cid, code, title in conn.execute(
            "SELECT course_id, course_code, title FROM courses ORDER BY course_id"):
        print(f"  [{cid}] {code} - {title}")


def register_student(conn):
    name = input("Enter full name: ").strip()
    if not name:
        print("Name cannot be empty.")
        return
    try:
        conn.execute("INSERT INTO students (full_name) VALUES (?)", (name,))
        conn.commit()
        print(f"Student '{name}' registered.")
    except sqlite3.IntegrityError:
        print(f"Warning: '{name}' is already registered.")


def enroll(conn):
    student = find_student(conn, input("Student name or ID: "))
    if student is None:
        print("Student not found.")
        return
    show_courses(conn)
    raw = input("Enter course IDs separated by commas: ")
    for part in raw.split(","):
        part = part.strip()
        if not part.isdigit():
            print(f"Skipped invalid course ID '{part}'.")
            continue
        course = conn.execute("SELECT course_code FROM courses WHERE course_id = ?",
                              (int(part),)).fetchone()
        if course is None:
            print(f"Course ID {part} does not exist.")
            continue
        try:
            conn.execute("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)",
                         (student[0], int(part)))
            conn.commit()
            print(f"Enrolled {student[1]} in {course[0]}.")
        except sqlite3.IntegrityError:
            print(f"Warning: {student[1]} is already enrolled in {course[0]}.")


def courses_of_student(conn):
    student = find_student(conn, input("Student name or ID: "))
    if student is None:
        print("Student not found.")
        return
    rows = conn.execute("""
        SELECT c.course_code, c.title FROM enrollments e
        JOIN courses c ON c.course_id = e.course_id
        WHERE e.student_id = ? ORDER BY c.course_code""", (student[0],)).fetchall()
    print(f"Courses of {student[1]}:")
    for code, title in rows:
        print(f"  {code} - {title}")
    if not rows:
        print("  (none)")


def students_in_course(conn):
    show_courses(conn)
    raw = input("Enter course ID: ").strip()
    if not raw.isdigit():
        print("Invalid course ID.")
        return
    course = conn.execute("SELECT course_code, title FROM courses WHERE course_id = ?",
                          (int(raw),)).fetchone()
    if course is None:
        print("Course not found.")
        return
    rows = conn.execute("""
        SELECT s.full_name FROM enrollments e
        JOIN students s ON s.student_id = e.student_id
        WHERE e.course_id = ? ORDER BY s.full_name""", (int(raw),)).fetchall()
    print(f"Students enrolled in {course[0]} - {course[1]}:")
    for (name,) in rows:
        print(f"  {name}")
    if not rows:
        print("  (none)")


def main():
    conn = connect()
    setup(conn)
    counts = [conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("students", "courses", "enrollments")]
    print(f"Database ready: {counts[0]} students, {counts[1]} courses, "
          f"{counts[2]} enrollments.")
    while True:
        print("\n=== Course Enrollment Tracker ===")
        print("1. Register new student")
        print("2. Enroll a student in courses")
        print("3. List courses of a student")
        print("4. List students in a course")
        print("5. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            register_student(conn)
        elif choice == "2":
            enroll(conn)
        elif choice == "3":
            courses_of_student(conn)
        elif choice == "4":
            students_in_course(conn)
        elif choice == "5":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please enter 1-5.")
    conn.close()


if __name__ == "__main__":
    main()