import streamlit as st

from database.db import (
    admin_exists,
    initialize_database,
)

from authentication.auth import (
    register_user,
    login_user
)

from frontend.dashboard import render_dashboard
from frontend.admin_dashboard import render_admin_dashboard
from frontend.upload import render_upload
from frontend.quiz_interface import (
    render_quiz,
    render_results
)
from frontend.analytics import render_analytics
from frontend.history import render_history
from frontend.profile import render_profile


st.set_page_config(
    page_title="EcoQuiz AI",
    page_icon="🌱",
    layout="wide"
)

initialize_database()


for key, default in (
    ("user_id", None),
    ("role", None),
    ("username", None),
    ("display_name", None),
):
    if key not in st.session_state:
        st.session_state[key] = default


if st.session_state.user_id is None:

    st.title("🌱 EcoQuiz AI")
    st.subheader(
        "AI-Powered Environmental Quiz Generator"
    )

    tab1, tab2 = st.tabs(["Login", "Register"])

    with tab1:
        username = st.text_input(
            "Username",
            key="login_username"
        )
        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login"):
            user = login_user(username, password)

            if user:
                st.session_state.user_id = user["id"]
                st.session_state.role = user["role"]
                st.session_state.username = user["username"]
                st.session_state.display_name = user.get(
                    "display_name"
                ) or user["username"]
                st.rerun()
            else:
                st.error("Invalid username or password.")

    with tab2:
        new_username = st.text_input("Create Username")
        display_name = st.text_input(
            "Display name (optional)"
        )
        new_password = st.text_input(
            "Create Password",
            type="password"
        )

        has_admin = admin_exists()

        role_options = ["student"]
        if not has_admin:
            role_options.append("admin")
            st.info(
                "No admin exists yet — you can create the "
                "first admin account."
            )
        else:
            role_options.append("admin")

        role = st.selectbox(
            "Register as",
            role_options,
            format_func=lambda x: (
                "Student" if x == "student" else "Admin"
            )
        )

        invite_code = None

        if role == "admin" and has_admin:
            invite_code = st.text_input(
                "Admin invite code",
                type="password",
                help="Required when an admin already exists."
            )

        if st.button("Register"):
            if new_username and new_password:
                success, message = register_user(
                    new_username,
                    new_password,
                    role=role,
                    invite_code=invite_code,
                    display_name=display_name or None
                )

                if success:
                    st.success(
                        "Registration successful! Please login."
                    )
                else:
                    st.error(message)
            else:
                st.warning("Please enter all fields.")


else:

    user_id = st.session_state.user_id
    role = st.session_state.role or "student"
    username = (
        st.session_state.display_name
        or st.session_state.username
        or "User"
    )

    st.sidebar.title("🌱 EcoQuiz AI")
    st.sidebar.caption(
        f"Signed in as **{username}** ({role})"
    )

    if role == "admin":
        pages = [
            "Admin Dashboard",
            "Upload Study Material",
            "Generate Quiz",
            "Quiz Results",
            "Quiz History",
            "Performance Analytics",
            "Profile",
        ]
    else:
        pages = [
            "Student Dashboard",
            "Upload Study Material",
            "Generate Quiz",
            "Quiz Results",
            "Quiz History",
            "Performance Analytics",
            "Profile",
        ]

    nav_override = st.session_state.pop("nav_override", None)

    if nav_override and nav_override in pages:
        st.session_state["nav_page"] = nav_override

    if "nav_page" not in st.session_state or st.session_state["nav_page"] not in pages:
        st.session_state["nav_page"] = pages[0]

    page = st.sidebar.radio(
        "Navigation",
        pages,
        key="nav_page"
    )

    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.rerun()

    if page == "Student Dashboard":
        render_dashboard(user_id, username)

    elif page == "Admin Dashboard":
        render_admin_dashboard()

    elif page == "Upload Study Material":
        render_upload(user_id, role=role)

    elif page == "Generate Quiz":
        render_quiz(user_id)

    elif page == "Quiz Results":
        render_results(user_id)

    elif page == "Quiz History":
        render_history(user_id, role=role)

    elif page == "Performance Analytics":
        render_analytics(user_id)

    elif page == "Profile":
        render_profile(user_id)
