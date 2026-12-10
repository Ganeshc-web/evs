import streamlit as st

from authentication.auth import change_password
from database.db import get_user_by_id, update_display_name


def render_profile(user_id):

    st.title("👤 Profile")

    user = get_user_by_id(user_id)

    if not user:
        st.error("User not found.")
        return

    _, username, role, display_name = user

    st.write(f"**Username:** {username}")
    st.write(f"**Role:** {role}")

    new_name = st.text_input(
        "Display name",
        value=display_name or username
    )

    if st.button("Save display name"):
        update_display_name(user_id, new_name.strip() or username)
        st.session_state.username = username
        st.session_state.display_name = new_name.strip() or username
        st.success("Display name updated.")

    st.divider()
    st.subheader("Change password")

    current = st.text_input(
        "Current password",
        type="password",
        key="cur_pw"
    )
    new_pw = st.text_input(
        "New password",
        type="password",
        key="new_pw"
    )
    confirm = st.text_input(
        "Confirm new password",
        type="password",
        key="confirm_pw"
    )

    if st.button("Update password"):
        if not current or not new_pw:
            st.warning("Fill all password fields.")
        elif new_pw != confirm:
            st.error("New passwords do not match.")
        elif len(new_pw) < 6:
            st.error("Use at least 6 characters.")
        else:
            ok, message = change_password(
                user_id,
                current,
                new_pw
            )
            if ok:
                st.success(message)
            else:
                st.error(message)
