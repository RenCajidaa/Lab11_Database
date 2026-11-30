import sqlite3

DB_NAME = "attendance.db"
STUDENTS = ["Anna Reyes", "Carlos Dela Cruz", "Mika Santos",
            "Renier Cajida", "Joshua Ramos"]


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
        CREATE TABLE IF NOT EXISTS attendance (
            record_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            att_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('Present', 'Absent')),
            UNIQUE (student_id, att_date),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )""")
    cur.executemany("INSERT OR IGNORE INTO students (full_name) VALUES (?)",
                    [(n,) for n in STUDENTS])
    conn.commit()


def find_student(conn, text):
    """Find a student by ID or by (part of) the full name."""
    text = text.strip()
    if text.isdigit():
        return conn.execute("SELECT student_id, full_name FROM students "
                            "WHERE student_id = ?", (int(text),)).fetchone()
    return conn.execute("SELECT student_id, full_name FROM students "
                        "WHERE full_name LIKE ?", ("%" + text + "%",)).fetchone()


def normalize_date(conn, text):
    """Use SQLite DATE() to validate and normalize a date; blank = today."""
    text = text.strip()
    if not text:
        return conn.execute("SELECT DATE('now', 'localtime')").fetchone()[0]
    return conn.execute("SELECT DATE(?)", (text,)).fetchone()[0]  # None if invalid


def mark_attendance(conn):
    student = find_student(conn, input("Student name or ID: "))
    if student is None:
        print("Student not found.")
        return
    day = normalize_date(conn, input("Date (YYYY-MM-DD, blank = today): "))
    if day is None:
        print("Invalid date. Use the format YYYY-MM-DD.")
        return
    answer = input("Status (P = Present, A = Absent): ").strip().upper()
    if answer not in ("P", "A"):
        print("Invalid status. Enter P or A.")
        return
    status = "Present" if answer == "P" else "Absent"
    existing = conn.execute("SELECT status FROM attendance WHERE student_id = ? "
                            "AND att_date = ?", (student[0], day)).fetchone()
    conn.execute("""
        INSERT INTO attendance (student_id, att_date, status) VALUES (?, ?, ?)
        ON CONFLICT (student_id, att_date) DO UPDATE SET status = excluded.status""",
                 (student[0], day, status))
    conn.commit()
    if existing:
        print(f"Warning: record for {student[1]} on {day} already existed "
              f"({existing[0]}). Updated to {status}.")
    else:
        print(f"Recorded: {student[1]} - {day} - {status}")


def view_by_student(conn):
    student = find_student(conn, input("Student name or ID: "))
    if student is None:
        print("Student not found.")
        return
    rows = conn.execute("SELECT att_date, status FROM attendance WHERE student_id = ? "
                        "ORDER BY DATE(att_date)", (student[0],)).fetchall()
    print(f"Attendance of {student[1]}:")
    for day, status in rows:
        print(f"  {day}  {status}")
    if not rows:
        print("  (no records)")
    else:
        present = sum(1 for _, s in rows if s == "Present")
        print(f"  Summary: {present} present, {len(rows) - present} absent")


def view_by_date(conn):
    day = normalize_date(conn, input("Date (YYYY-MM-DD, blank = today): "))
    if day is None:
        print("Invalid date. Use the format YYYY-MM-DD.")
        return
    rows = conn.execute("""
        SELECT s.full_name, a.status FROM attendance a
        JOIN students s ON s.student_id = a.student_id
        WHERE DATE(a.att_date) = DATE(?) ORDER BY s.full_name""", (day,)).fetchall()
    print(f"Attendance on {day}:")
    for name, status in rows:
        print(f"  {name:<18} {status}")
    if not rows:
        print("  (no records)")


def main():
    conn = connect()
    setup(conn)
    while True:
        print("\n=== Attendance Recording System ===")
        print("1. Mark attendance")
        print("2. View attendance of a student")
        print("3. View attendance on a date")
        print("4. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            mark_attendance(conn)
        elif choice == "2":
            view_by_student(conn)
        elif choice == "3":
            view_by_date(conn)
        elif choice == "4":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please enter 1-4.")
    conn.close()


if __name__ == "__main__":
    main()