import streamlit as st

from database.db import get_attempts


def render_dashboard(user_id):

    st.title("🌱 Welcome to EcoQuiz AI!")

    st.write(
        "Your AI-powered environmental learning companion."
    )

    attempts = get_attempts(user_id)

    total_quizzes = len(attempts)

    if total_quizzes:

        average = sum(
            row[8] for row in attempts
        ) / total_quizzes

    else:

        average = 0

    col1, col2 = st.columns(2)

    col1.metric(
        "Quizzes Attempted",
        total_quizzes
    )

    col2.metric(
        "Average Performance",
        f"{average:.1f}%"
    )

    st.divider()

    st.markdown("""
    ### What would you like to do today?

    📚 Upload environmental study materials.

    📝 Generate chapter-wise practice quizzes.

    🎯 Challenge yourself with full-syllabus quizzes.

    📊 Track your academic performance.

    🌍 Learn more about environmental sustainability.
    """)