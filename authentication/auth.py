import hashlib
import secrets

from database.db import get_connection


def hash_password(password, salt):

    return hashlib.pbkdf2_hmac(

        "sha256",

        password.encode(),

        salt.encode(),

        100000

    ).hex()


def register_user(username, password):

    conn = get_connection()

    cursor = conn.cursor()

    salt = secrets.token_hex(16)

    password_hash = hash_password(password, salt)

    try:

        cursor.execute("""
            INSERT INTO users
            (username, password_hash, salt)

            VALUES (?, ?, ?)
        """, (
            username,
            password_hash,
            salt
        ))

        conn.commit()

        return True

    except Exception:

        return False

    finally:

        conn.close()


def login_user(username, password):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, password_hash, salt
        FROM users
        WHERE username = ?
    """, (username,))

    user = cursor.fetchone()

    conn.close()

    if not user:

        return None

    user_id, stored_hash, salt = user

    entered_hash = hash_password(password, salt)

    if secrets.compare_digest(
        stored_hash,
        entered_hash
    ):

        return user_id

    return None