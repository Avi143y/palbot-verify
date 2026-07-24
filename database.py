import sqlite3

conn = sqlite3.connect(
    "database.db",
    check_same_thread=False
)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS verified_students (
    discord_id TEXT PRIMARY KEY,
    username TEXT NOT NULL,
    student_id TEXT UNIQUE NOT NULL,
    student_name TEXT NOT NULL,
    verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()


def is_discord_verified(discord_id):
    cursor.execute(
        "SELECT 1 FROM verified_students WHERE discord_id = ?",
        (str(discord_id),)
    )
    return cursor.fetchone() is not None


def is_student_verified(student_id):
    cursor.execute(
        "SELECT 1 FROM verified_students WHERE student_id = ?",
        (student_id,)
    )
    return cursor.fetchone() is not None


def add_verification(discord_id, username, student_id, student_name):
    cursor.execute(
        """
        INSERT INTO verified_students
        (discord_id, username, student_id, student_name)
        VALUES (?, ?, ?, ?)
        """,
        (
            str(discord_id),
            username,
            student_id,
            student_name
        )
    )
conn.commit()
def total_verified():
    cursor.execute(
        "SELECT COUNT(*) FROM verified_students"
    )
    return cursor.fetchone()[0]
def get_by_student_id(student_id):
    cursor.execute(
        """
        SELECT discord_id, username, student_id,
               student_name, verified_at
        FROM verified_students
        WHERE student_id = ?
        """,
        (student_id,)
    )

    return cursor.fetchone()


def get_by_discord_id(discord_id):
    cursor.execute(
        """
        SELECT discord_id, username, student_id,
               student_name, verified_at
        FROM verified_students
        WHERE discord_id = ?
        """,
        (str(discord_id),)
    )

    return cursor.fetchone()


def remove_verification(discord_id):
    cursor.execute(
        "DELETE FROM verified_students WHERE discord_id = ?",
        (str(discord_id),)
    )

    conn.commit()import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS verified_students (
    discord_id TEXT PRIMARY KEY,
    username TEXT NOT NULL,
    student_id TEXT UNIQUE NOT NULL,
    student_name TEXT NOT NULL,
    verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()


def is_discord_verified(discord_id):
    cursor.execute(
        "SELECT 1 FROM verified_students WHERE discord_id = ?",
        (str(discord_id),)
    )
    return cursor.fetchone() is not None


def is_student_verified(student_id):
    cursor.execute(
        "SELECT 1 FROM verified_students WHERE student_id = ?",
        (student_id,)
    )
    return cursor.fetchone() is not None


def add_verification(discord_id, username, student_id, student_name):
    cursor.execute(
        """
        INSERT INTO verified_students
        (discord_id, username, student_id, student_name)
        VALUES (?, ?, ?, ?)
        """,
        (
            str(discord_id),
            username,
            student_id,
            student_name
        )
    )
def total_verified():
    cursor.execute(
        "SELECT COUNT(*) FROM verified_students"
    )
    return cursor.fetchone()[0]
def get_by_student_id(student_id):
    cursor.execute(
        """
        SELECT discord_id, username, student_id,
               student_name, verified_at
        FROM verified_students
        WHERE student_id = ?
        """,
        (student_id,)
    )

    return cursor.fetchone()


def get_by_discord_id(discord_id):
    cursor.execute(
        """
        SELECT discord_id, username, student_id,
               student_name, verified_at
        FROM verified_students
        WHERE discord_id = ?
        """,
        (str(discord_id),)
    )

    return cursor.fetchone()


def remove_verification(discord_id):
    cursor.execute(
        "DELETE FROM verified_students WHERE discord_id = ?",
        (str(discord_id),)
    )

    conn.commit()
    conn.commit()
