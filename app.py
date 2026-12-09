import streamlit as st

from database.db import initialize_database

from authentication.auth import (
    register_user,
    login_user
)

from frontend.dashboard import render_dashboard

from frontend.upload import render_upload

from frontend.quiz_interface import (
    render_quiz,
    render_results
)

from frontend.analytics import render_analytics


st.set_page_config(

    page_title="EcoQuiz AI",

    page_icon="🌱",

    layout="wide"

)

initialize_database()


# SESSION STATE

if "user_id" not in st.session_state:

    st.session_state.user_id = None


# AUTHENTICATION

if st.session_state.user_id is None:

    st.title("🌱 EcoQuiz AI")

    st.subheader(
        "AI-Powered Environmental Quiz Generator"
    )

    tab1, tab2 = st.tabs([
        "Login",
        "Register"
    ])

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

            user_id = login_user(
                username,
                password
            )

            if user_id:

                st.session_state.user_id = user_id

                st.rerun()

            else:

                st.error(
                    "Invalid username or password."
                )

    with tab2:

        new_username = st.text_input(
            "Create Username"
        )

        new_password = st.text_input(
            "Create Password",
            type="password"
        )

        if st.button("Register"):

            if new_username and new_password:

                success = register_user(
                    new_username,
                    new_password
                )

                if success:

                    st.success(
                        "Registration successful! Please login."
                    )

                else:

                    st.error(
                        "Username already exists."
                    )

            else:

                st.warning(
                    "Please enter all fields."
                )


# MAIN APPLICATION

else:

    user_id = st.session_state.user_id

    st.sidebar.title("🌱 EcoQuiz AI")

    page = st.sidebar.radio(

        "Navigation",

        [

            "Dashboard",

            "Upload Study Material",

            "Generate Quiz",

            "Quiz Results",

            "Performance Analytics"

        ]

    )

    if st.sidebar.button("Logout"):

        st.session_state.clear()

        st.rerun()

    if page == "Dashboard":

        render_dashboard(user_id)

    elif page == "Upload Study Material":

        render_upload(user_id)

    elif page == "Generate Quiz":

        render_quiz(user_id)

    elif page == "Quiz Results":

        render_results()

    elif page == "Performance Analytics":

        render_analytics(user_id)