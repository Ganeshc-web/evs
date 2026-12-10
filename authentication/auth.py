import hashlib
import secrets

from database.db import (
    admin_exists,
    get_connection,
    update_password,
)
from config.settings import ADMIN_INVITE_CODE


def hash_password(password, salt):

    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        100000
    ).hex()


def register_user(
    username,
    password,
    role="student",
    invite_code=None,
    display_name=None
):

    role = (role or "student").lower()

    if role not in ("student", "admin"):
        role = "student"

    if role == "admin":
        # First admin is free; later admins need invite code
        if admin_exists():
            if not invite_code or invite_code != ADMIN_INVITE_CODE:
                return False, "Invalid admin invite code."

    conn = get_connection()
    cursor = conn.cursor()

    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)

    try:
        cursor.execute("""
            INSERT INTO users
            (username, password_hash, salt, role, display_name)
            VALUES (?, ?, ?, ?, ?)
        """, (
            username,
            password_hash,
            salt,
            role,
            display_name or username
        ))

        conn.commit()
        return True, "ok"

    except Exception:
        return False, "Username already exists."

    finally:
        conn.close()


def login_user(username, password):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, password_hash, salt, role, username, display_name
        FROM users
        WHERE username = ?
    """, (username,))

    user = cursor.fetchone()
    conn.close()

    if not user:
        return None

    user_id, stored_hash, salt, role, uname, display_name = user
    entered_hash = hash_password(password, salt)

    if secrets.compare_digest(entered_hash, stored_hash):
        return {
            "id": user_id,
            "username": uname,
            "role": role or "student",
            "display_name": display_name or uname,
        }

    return None


def change_password(user_id, current_password, new_password):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT password_hash, salt
        FROM users
        WHERE id = ?
    """, (user_id,))

    row = cursor.fetchone()
    conn.close()

    if not row:
        return False, "User not found."

    stored_hash, salt = row
    entered = hash_password(current_password, salt)

    if not secrets.compare_digest(entered, stored_hash):
        return False, "Current password is incorrect."

    new_salt = secrets.token_hex(16)
    new_hash = hash_password(new_password, new_salt)
    update_password(user_id, new_hash, new_salt)

    return True, "Password updated."
