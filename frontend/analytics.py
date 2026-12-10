import streamlit as st

import pandas as pd

import plotly.express as px

from database.db import get_attempts


def render_analytics(user_id):

    st.title("📊 Student Performance Dashboard")

    attempts = get_attempts(user_id)

    if not attempts:

        st.info(
            "You haven't attempted any quizzes yet."
        )

        return

    columns = [
        "id",
        "user_id",
        "material_id",
        "scope",
        "chapter",
        "difficulty",
        "grade_level",
        "age_group",
        "total_questions",
        "correct_answers",
        "score",
        "questions",
        "answers",
        "created_at",
        "timed",
        "time_limit_sec",
    ]

    df = pd.DataFrame(
        attempts,
        columns=columns
    )

    total_quizzes = len(df)

    average_score = df["score"].mean()

    highest_score = df["score"].max()

    total_questions = df["total_questions"].sum()

    col1, col2 = st.columns(2)

    col3, col4 = st.columns(2)

    col1.metric(
        "Total Quizzes",
        total_quizzes
    )

    col2.metric(
        "Average Score",
        f"{average_score:.1f}%"
    )

    col3.metric(
        "Highest Score",
        f"{highest_score:.1f}%"
    )

    col4.metric(
        "Questions Attempted",
        int(total_questions)
    )

    st.divider()

    st.subheader("📈 Performance Over Time")

    df["created_at"] = pd.to_datetime(
        df["created_at"]
    )

    df = df.sort_values("created_at")

    fig = px.line(

        df,

        x="created_at",

        y="score",

        markers=True,

        title="Quiz Score Progress"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("📚 Chapter-wise Performance")

    chapter_df = df[
        df["scope"] == "Chapter-wise Quiz"
    ]

    if not chapter_df.empty:

        fig = px.bar(

            chapter_df,

            x="chapter",

            y="score",

            color="difficulty",

            title="Chapter-wise Scores"

        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.subheader("🕒 Quiz History")

    st.dataframe(

        df[[
            "created_at",
            "scope",
            "chapter",
            "grade_level",
            "age_group",
            "difficulty",
            "total_questions",
            "correct_answers",
            "score"
        ]],

        use_container_width=True,

        hide_index=True

    )