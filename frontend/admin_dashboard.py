import streamlit as st
import pandas as pd

from database.db import (
    build_mistake_profile,
    get_all_student_attempts,
    get_attempts,
    get_recommendation,
    get_student_performance_summary,
    save_recommendation,
)

from rag.learning_coach import suggest_focus_areas


def render_admin_dashboard():

    st.title("Admin Dashboard")
    st.write(
        "Monitor every student's performance and see "
        "where AI recommends attention."
    )

    summary = get_student_performance_summary()

    if not summary:
        st.info("No students registered yet.")
        return

    df = pd.DataFrame(
        summary,
        columns=[
            "student_id",
            "username",
            "quiz_count",
            "avg_score",
            "total_questions",
            "correct_answers",
            "last_attempt",
        ]
    )

    needs_help = df[
        (df["quiz_count"] > 0) & (df["avg_score"] < 60)
    ]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Students", len(df))
    c2.metric(
        "Active Quiz Takers",
        int((df["quiz_count"] > 0).sum())
    )
    c3.metric(
        "Class Avg Score",
        f"{df['avg_score'].mean():.1f}%"
    )
    c4.metric("Need Attention", len(needs_help))

    st.subheader("All Student Performance")

    export_df = df[[
        "username",
        "quiz_count",
        "avg_score",
        "total_questions",
        "correct_answers",
        "last_attempt",
    ]].rename(columns={
        "username": "Student",
        "quiz_count": "Quizzes",
        "avg_score": "Avg Score %",
        "total_questions": "Questions",
        "correct_answers": "Correct",
        "last_attempt": "Last Attempt",
    })

    st.dataframe(
        export_df,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Export class scores (CSV)",
        data=export_df.to_csv(index=False).encode("utf-8"),
        file_name="ecoquiz_class_scores.csv",
        mime="text/csv",
    )

    st.subheader("AI Class Attention Report")

    saved = get_recommendation(None, "admin_class")

    if saved and "admin_coach" not in st.session_state:
        st.session_state["admin_coach"] = saved["payload"]
        st.caption(f"Saved report from {saved['created_at']}")

    if st.button("Generate / refresh AI suggestions", key="admin_ai"):
        with st.spinner("Analyzing class mistakes..."):
            try:
                profile = build_mistake_profile()
                coach = suggest_focus_areas(
                    profile,
                    audience="admin teacher"
                )
                save_recommendation(None, "admin_class", coach)
                st.session_state["admin_coach"] = coach
            except Exception as exc:
                st.error(f"AI report failed: {exc}")

    coach = st.session_state.get("admin_coach")

    if coach:
        st.info(coach.get("summary", ""))

        for item in coach.get("attention_needed", []):
            st.markdown(
                f"**{item.get('topic')}** "
                f"({item.get('priority', 'medium')})"
            )
            st.write(item.get("why", ""))
            st.caption(item.get("action", ""))

        st.markdown("#### Suggested practice for class")

        for q in coach.get("practice_questions", []):
            st.write(
                f"- **{q.get('topic')}:** {q.get('question')} "
                f"_Hint: {q.get('hint')}_"
            )

    st.divider()
    st.subheader("Inspect a Student")

    options = {
        f"{row[1]} (avg {row[3]:.1f}%)": row[0]
        for row in summary
    }

    selected = st.selectbox(
        "Select student",
        list(options.keys())
    )
    student_id = options[selected]
    attempts = get_attempts(student_id)

    if not attempts:
        st.warning("This student has no quiz attempts yet.")
    else:
        attempt_df = pd.DataFrame(
            attempts,
            columns=[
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
        )

        history_view = attempt_df[[
            "created_at",
            "chapter",
            "grade_level",
            "difficulty",
            "score",
            "correct_answers",
            "total_questions",
        ]]

        st.dataframe(
            history_view,
            use_container_width=True,
            hide_index=True,
        )

        st.download_button(
            "Export this student's history (CSV)",
            data=history_view.to_csv(index=False).encode("utf-8"),
            file_name=f"ecoquiz_student_{student_id}_history.csv",
            mime="text/csv",
            key="export_student_csv"
        )

        if st.button("AI tips for this student", key="student_ai"):
            with st.spinner("Building student focus plan..."):
                try:
                    profile = build_mistake_profile(student_id)
                    tips = suggest_focus_areas(
                        profile,
                        audience="admin reviewing one student"
                    )
                    save_recommendation(
                        student_id,
                        "admin_student",
                        tips
                    )
                    st.session_state["student_coach"] = (
                        student_id,
                        tips
                    )
                except Exception as exc:
                    st.error(f"Could not build tips: {exc}")

        packed = st.session_state.get("student_coach")

        if packed and packed[0] == student_id:
            tips = packed[1]
            st.success(tips.get("summary", ""))

            for item in tips.get("attention_needed", []):
                st.markdown(f"**Focus: {item.get('topic')}**")
                st.write(item.get("why", ""))
                st.caption(item.get("action", ""))

            for q in tips.get("practice_questions", []):
                st.write(
                    f"- {q.get('question')} "
                    f"(topic: {q.get('topic')})"
                )

    st.divider()
    st.subheader("Recent Class Attempts")

    all_attempts = get_all_student_attempts()[:30]
    recent = pd.DataFrame(
        all_attempts,
        columns=[
            "id",
            "user_id",
            "username",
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
        ]
    )

    if not recent.empty:
        st.dataframe(
            recent[[
                "created_at",
                "username",
                "chapter",
                "difficulty",
                "score",
            ]],
            use_container_width=True,
            hide_index=True,
        )
