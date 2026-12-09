import sqlite3
import json

from config.settings import DATABASE_PATH


def get_connection():

    return sqlite3.connect(
        DATABASE_PATH,
        check_same_thread=False
    )


def initialize_database():

    conn = get_connection()

    cursor = conn.cursor()

    # Student accounts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT UNIQUE NOT NULL,

            password_hash TEXT NOT NULL,

            salt TEXT NOT NULL
        )
    """)

    # Uploaded materials
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS materials (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            filename TEXT NOT NULL,

            chapters TEXT,

            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # Quiz attempts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attempts (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            material_id INTEGER NOT NULL,

            scope TEXT,

            chapter TEXT,

            difficulty TEXT,

            total_questions INTEGER,

            correct_answers INTEGER,

            score REAL,

            questions TEXT,

            answers TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    conn.commit()

    conn.close()


def save_material(user_id, filename, chapters):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO materials
        (user_id, filename, chapters)

        VALUES (?, ?, ?)
    """, (
        user_id,
        filename,
        json.dumps(chapters)
    ))

    material_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return material_id


def get_materials(user_id):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, filename, chapters
        FROM materials
        WHERE user_id = ?
    """, (user_id,))

    rows = cursor.fetchall()

    conn.close()

    return rows


def save_attempt(
    user_id,
    material_id,
    scope,
    chapter,
    difficulty,
    questions,
    answers,
    correct_answers
):

    conn = get_connection()

    cursor = conn.cursor()

    total = len(questions)

    score = (correct_answers / total) * 100

    cursor.execute("""
        INSERT INTO attempts (

            user_id,
            material_id,
            scope,
            chapter,
            difficulty,
            total_questions,
            correct_answers,
            score,
            questions,
            answers

        )

        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (

        user_id,
        material_id,
        scope,
        chapter,
        difficulty,
        total,
        correct_answers,
        score,
        json.dumps(questions),
        json.dumps(answers)

    ))

    conn.commit()

    conn.close()


def get_attempts(user_id):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM attempts
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (user_id,))

    rows = cursor.fetchall()

    conn.close()

    return rows