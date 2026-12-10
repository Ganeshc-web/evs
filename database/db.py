import sqlite3
import json

from config.settings import DATABASE_PATH


def get_connection():

    return sqlite3.connect(
        DATABASE_PATH,
        check_same_thread=False
    )


def _ensure_column(cursor, table, column, definition):

    cursor.execute(f"PRAGMA table_info({table})")

    existing = {
        row[1]
        for row in cursor.fetchall()
    }

    if column not in existing:
        cursor.execute(
            f"ALTER TABLE {table} "
            f"ADD COLUMN {column} {definition}"
        )


def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            display_name TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            chapters TEXT,
            is_shared INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material_id INTEGER NOT NULL,
            student_id INTEGER,
            assigned_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(material_id, student_id),
            FOREIGN KEY(material_id) REFERENCES materials(id),
            FOREIGN KEY(student_id) REFERENCES users(id),
            FOREIGN KEY(assigned_by) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            material_id INTEGER NOT NULL,
            scope TEXT,
            chapter TEXT,
            difficulty TEXT,
            grade_level TEXT,
            age_group TEXT,
            total_questions INTEGER,
            correct_answers INTEGER,
            score REAL,
            questions TEXT,
            answers TEXT,
            timed INTEGER DEFAULT 0,
            time_limit_sec INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            audience TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, audience),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    _ensure_column(cursor, "users", "role", "TEXT NOT NULL DEFAULT 'student'")
    _ensure_column(cursor, "users", "display_name", "TEXT")
    _ensure_column(cursor, "materials", "is_shared", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(cursor, "attempts", "grade_level", "TEXT")
    _ensure_column(cursor, "attempts", "age_group", "TEXT")
    _ensure_column(cursor, "attempts", "timed", "INTEGER DEFAULT 0")
    _ensure_column(cursor, "attempts", "time_limit_sec", "INTEGER")

    conn.commit()
    conn.close()


def save_material(user_id, filename, chapters, is_shared=False):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO materials
        (user_id, filename, chapters, is_shared)
        VALUES (?, ?, ?, ?)
    """, (
        user_id,
        filename,
        json.dumps(chapters),
        1 if is_shared else 0
    ))

    material_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return material_id


def get_materials(user_id):
    """Own uploads plus materials assigned to this student."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT DISTINCT
            m.id,
            m.filename,
            m.chapters,
            m.user_id,
            m.is_shared
        FROM materials m
        WHERE m.user_id = ?
           OR m.id IN (
                SELECT material_id
                FROM assignments
                WHERE student_id = ?
                   OR student_id IS NULL
           )
        ORDER BY m.id DESC
    """, (user_id, user_id))

    rows = cursor.fetchall()
    conn.close()

    return rows


def get_admin_materials(admin_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, filename, chapters, is_shared, user_id
        FROM materials
        WHERE user_id = ?
        ORDER BY id DESC
    """, (admin_id,))

    rows = cursor.fetchall()
    conn.close()

    return rows


def get_material_by_id(material_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, user_id, filename, chapters, is_shared
        FROM materials
        WHERE id = ?
    """, (material_id,))

    row = cursor.fetchone()
    conn.close()

    return row


def assign_material(material_id, assigned_by, student_id=None):
    """
    student_id=None means assign to all current students
    (one row with student_id NULL as class-wide flag),
    plus individual rows for each student for easy querying.
    """

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE materials SET is_shared = 1 WHERE id = ?",
        (material_id,)
    )

    if student_id is not None:
        cursor.execute("""
            INSERT OR IGNORE INTO assignments
            (material_id, student_id, assigned_by)
            VALUES (?, ?, ?)
        """, (material_id, student_id, assigned_by))
    else:
        cursor.execute("""
            INSERT OR IGNORE INTO assignments
            (material_id, student_id, assigned_by)
            VALUES (?, NULL, ?)
        """, (material_id, assigned_by))

        cursor.execute("""
            SELECT id FROM users WHERE role = 'student'
        """)
        students = cursor.fetchall()

        for (sid,) in students:
            cursor.execute("""
                INSERT OR IGNORE INTO assignments
                (material_id, student_id, assigned_by)
                VALUES (?, ?, ?)
            """, (material_id, sid, assigned_by))

    conn.commit()
    conn.close()


def get_assignments_for_material(material_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT a.id, a.student_id, u.username, a.created_at
        FROM assignments a
        LEFT JOIN users u ON u.id = a.student_id
        WHERE a.material_id = ?
        ORDER BY a.created_at DESC
    """, (material_id,))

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
    correct_answers,
    grade_level=None,
    age_group=None,
    timed=False,
    time_limit_sec=None
):

    conn = get_connection()
    cursor = conn.cursor()

    total = len(questions)
    score = (correct_answers / total) * 100 if total else 0

    cursor.execute("""
        INSERT INTO attempts (
            user_id,
            material_id,
            scope,
            chapter,
            difficulty,
            grade_level,
            age_group,
            total_questions,
            correct_answers,
            score,
            questions,
            answers,
            timed,
            time_limit_sec
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        material_id,
        scope,
        chapter,
        difficulty,
        grade_level,
        age_group,
        total,
        correct_answers,
        score,
        json.dumps(questions),
        json.dumps(answers),
        1 if timed else 0,
        time_limit_sec
    ))

    conn.commit()
    conn.close()


def get_previous_questions(
    user_id,
    material_id,
    chapter=None
):

    conn = get_connection()
    cursor = conn.cursor()

    if chapter:
        cursor.execute("""
            SELECT questions
            FROM attempts
            WHERE user_id = ?
            AND material_id = ?
            AND chapter = ?
            ORDER BY created_at DESC
        """, (user_id, material_id, chapter))
    else:
        cursor.execute("""
            SELECT questions
            FROM attempts
            WHERE user_id = ?
            AND material_id = ?
            ORDER BY created_at DESC
        """, (user_id, material_id))

    rows = cursor.fetchall()
    conn.close()

    previous = []

    for (questions_json,) in rows:
        try:
            questions = json.loads(questions_json)
        except (TypeError, json.JSONDecodeError):
            continue

        for question in questions:
            text = question.get("question")
            if text:
                previous.append(text)

    return previous


def get_attempts(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            user_id,
            material_id,
            scope,
            chapter,
            difficulty,
            grade_level,
            age_group,
            total_questions,
            correct_answers,
            score,
            questions,
            answers,
            created_at,
            timed,
            time_limit_sec
        FROM attempts
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (user_id,))

    rows = cursor.fetchall()
    conn.close()

    return rows


def get_attempt_by_id(attempt_id, user_id=None):

    conn = get_connection()
    cursor = conn.cursor()

    if user_id is None:
        cursor.execute("""
            SELECT
                id, user_id, material_id, scope, chapter,
                difficulty, grade_level, age_group,
                total_questions, correct_answers, score,
                questions, answers, created_at, timed,
                time_limit_sec
            FROM attempts
            WHERE id = ?
        """, (attempt_id,))
    else:
        cursor.execute("""
            SELECT
                id, user_id, material_id, scope, chapter,
                difficulty, grade_level, age_group,
                total_questions, correct_answers, score,
                questions, answers, created_at, timed,
                time_limit_sec
            FROM attempts
            WHERE id = ? AND user_id = ?
        """, (attempt_id, user_id))

    row = cursor.fetchone()
    conn.close()

    return row


def get_recent_average_score(user_id, limit=5):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT score FROM attempts
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT ?
    """, (user_id, limit))

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return None

    return sum(r[0] for r in rows) / len(rows)


def suggest_difficulty(user_id):

    avg = get_recent_average_score(user_id)

    if avg is None:
        return "Medium", "No history yet — starting at Medium."

    if avg >= 80:
        return "Hard", f"Recent avg {avg:.0f}% — suggesting Hard."

    if avg >= 55:
        return "Medium", f"Recent avg {avg:.0f}% — suggesting Medium."

    return "Easy", f"Recent avg {avg:.0f}% — suggesting Easy."


def get_user_by_id(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, username, role, display_name
        FROM users
        WHERE id = ?
    """, (user_id,))

    row = cursor.fetchone()
    conn.close()

    return row


def admin_exists():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'admin'"
    )
    count = cursor.fetchone()[0]
    conn.close()

    return count > 0


def update_display_name(user_id, display_name):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users SET display_name = ? WHERE id = ?
    """, (display_name, user_id))

    conn.commit()
    conn.close()


def update_password(user_id, password_hash, salt):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users
        SET password_hash = ?, salt = ?
        WHERE id = ?
    """, (password_hash, salt, user_id))

    conn.commit()
    conn.close()


def get_all_students():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, username, display_name
        FROM users
        WHERE role = 'student'
        ORDER BY username
    """)

    rows = cursor.fetchall()
    conn.close()

    return rows


def get_all_student_attempts():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            a.id,
            a.user_id,
            u.username,
            a.material_id,
            a.scope,
            a.chapter,
            a.difficulty,
            a.grade_level,
            a.age_group,
            a.total_questions,
            a.correct_answers,
            a.score,
            a.questions,
            a.answers,
            a.created_at
        FROM attempts a
        JOIN users u ON u.id = a.user_id
        WHERE u.role = 'student'
        ORDER BY a.created_at DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    return rows


def get_student_performance_summary():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            u.id,
            u.username,
            COUNT(a.id) AS quiz_count,
            COALESCE(AVG(a.score), 0) AS avg_score,
            COALESCE(SUM(a.total_questions), 0) AS total_questions,
            COALESCE(SUM(a.correct_answers), 0) AS correct_answers,
            MAX(a.created_at) AS last_attempt
        FROM users u
        LEFT JOIN attempts a ON a.user_id = u.id
        WHERE u.role = 'student'
        GROUP BY u.id, u.username
        ORDER BY avg_score ASC, u.username ASC
    """)

    rows = cursor.fetchall()
    conn.close()

    return rows


def save_recommendation(user_id, audience, payload):
    # Use 0 for class-wide / admin reports (UNIQUE needs non-NULL)

    stored_user_id = 0 if user_id is None else user_id

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO recommendations (user_id, audience, payload)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, audience) DO UPDATE SET
            payload = excluded.payload,
            created_at = CURRENT_TIMESTAMP
    """, (
        stored_user_id,
        audience,
        json.dumps(payload)
    ))

    conn.commit()
    conn.close()


def get_recommendation(user_id, audience):

    stored_user_id = 0 if user_id is None else user_id

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT payload, created_at
        FROM recommendations
        WHERE user_id = ?
          AND audience = ?
    """, (stored_user_id, audience))

    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    try:
        return {
            "payload": json.loads(row[0]),
            "created_at": row[1],
        }
    except (TypeError, json.JSONDecodeError):
        return None


def build_mistake_profile(user_id=None):

    conn = get_connection()
    cursor = conn.cursor()

    if user_id is None:
        cursor.execute("""
            SELECT a.user_id, u.username, a.material_id,
                   a.chapter, a.questions, a.answers, a.score
            FROM attempts a
            JOIN users u ON u.id = a.user_id
            WHERE u.role = 'student'
            ORDER BY a.created_at DESC
        """)
    else:
        cursor.execute("""
            SELECT a.user_id, u.username, a.material_id,
                   a.chapter, a.questions, a.answers, a.score
            FROM attempts a
            JOIN users u ON u.id = a.user_id
            WHERE a.user_id = ?
            ORDER BY a.created_at DESC
        """, (user_id,))

    rows = cursor.fetchall()
    conn.close()

    topic_stats = {}
    mistake_samples = []

    for (
        attempt_user_id,
        username,
        material_id,
        attempt_chapter,
        questions_json,
        answers_json,
        score
    ) in rows:

        try:
            questions = json.loads(questions_json)
            answers = json.loads(answers_json)
        except (TypeError, json.JSONDecodeError):
            continue

        for question, answer in zip(questions, answers):
            chapter = (
                question.get("chapter")
                or attempt_chapter
                or "General Content"
            )

            stats = topic_stats.setdefault(chapter, {
                "topic": chapter,
                "total": 0,
                "wrong": 0,
                "material_ids": set(),
                "user_ids": set(),
            })

            stats["total"] += 1
            stats["material_ids"].add(material_id)
            stats["user_ids"].add(attempt_user_id)

            if answer != question.get("answer"):
                stats["wrong"] += 1

                if len(mistake_samples) < 40:
                    mistake_samples.append({
                        "username": username,
                        "user_id": attempt_user_id,
                        "material_id": material_id,
                        "topic": chapter,
                        "question": question.get("question"),
                        "student_answer": answer,
                        "correct_answer": question.get("answer"),
                        "explanation": question.get("explanation"),
                        "source_page": question.get("source_page"),
                        "score": score,
                    })

    topics = []

    for chapter, stats in topic_stats.items():
        total = stats["total"] or 1
        wrong = stats["wrong"]
        topics.append({
            "topic": chapter,
            "total": total,
            "wrong": wrong,
            "accuracy": round(((total - wrong) / total) * 100, 1),
            "material_id": next(iter(stats["material_ids"]), None),
            "students_affected": len(stats["user_ids"]),
        })

    topics.sort(key=lambda item: (item["accuracy"], -item["wrong"]))

    return {
        "weak_topics": topics,
        "mistake_samples": mistake_samples,
    }
