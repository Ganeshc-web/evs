import streamlit as st

from database.db import (
    build_mistake_profile,
    get_attempts,
    get_recommendation,
    save_recommendation,
)

from rag.learning_coach import (
    get_topic_study_pack,
    suggest_focus_areas,
)


def render_dashboard(user_id, username=None):

    name = username or "Student"

    st.title(f"🎓 Student Dashboard — {name}")
    st.write(
        "Track your progress and get AI focus suggestions."
    )

    attempts = get_attempts(user_id)
    total_quizzes = len(attempts)

    if total_quizzes:
        average = sum(row[10] for row in attempts) / total_quizzes
    else:
        average = 0

    c1, c2, c3 = st.columns(3)
    c1.metric("Quizzes Attempted", total_quizzes)
    c2.metric("Average Performance", f"{average:.1f}%")
    c3.metric(
        "Questions Practiced",
        sum(row[8] for row in attempts) if attempts else 0
    )

    st.divider()
    st.subheader("AI Study Coach")

    saved = get_recommendation(user_id, "student")

    if saved and "my_coach" not in st.session_state:
        st.session_state["my_coach"] = (
            saved["payload"],
            build_mistake_profile(user_id),
        )
        st.caption(f"Saved plan from {saved['created_at']}")

    if not attempts:
        st.info("Take a quiz to unlock weak-topic suggestions.")
    else:
        if st.button("Get / refresh my focus plan"):
            with st.spinner("Reviewing your mistakes..."):
                profile = build_mistake_profile(user_id)
                try:
                    coach = suggest_focus_areas(
                        profile,
                        audience="student"
                    )
                    save_recommendation(
                        user_id,
                        "student",
                        coach
                    )
                    st.session_state["my_coach"] = (coach, profile)
                except Exception as exc:
                    st.error(f"Could not build focus plan: {exc}")

        packed = st.session_state.get("my_coach")

        if packed:
            coach, profile = packed
            st.info(coach.get("summary", ""))

            for item in coach.get("attention_needed", []):
                topic = item.get("topic", "General Content")

                st.markdown(
                    f"**Needs attention: {topic}** "
                    f"({item.get('priority', 'medium')})"
                )
                st.write(item.get("why", ""))
                st.caption(item.get("action", ""))

                topic_meta = next(
                    (
                        t for t in profile.get("weak_topics", [])
                        if t.get("topic") == topic
                    ),
                    None
                )
                material_id = (
                    topic_meta.get("material_id")
                    if topic_meta
                    else None
                )

                b1, b2 = st.columns(2)

                with b1:
                    if material_id and st.button(
                        f"View more · learn {topic}",
                        key=f"learn_{topic}"
                    ):
                        pack = get_topic_study_pack(
                            user_id=user_id,
                            material_id=material_id,
                            topic=topic,
                        )
                        st.session_state["topic_study"] = pack

                with b2:
                    if material_id and st.button(
                        f"Practice quiz · {topic}",
                        key=f"practice_dash_{topic}"
                    ):
                        st.session_state["quiz_prefill"] = {
                            "material_id": material_id,
                            "chapter": topic,
                            "practice_weak": True,
                        }
                        st.session_state["nav_override"] = (
                            "Generate Quiz"
                        )
                        st.rerun()

            st.markdown("#### Suggested practice questions")

            for q in coach.get("practice_questions", []):
                st.write(
                    f"- **{q.get('topic')}:** {q.get('question')}"
                )
                st.caption(f"Hint: {q.get('hint')}")

            if st.button("Practice all weak topics"):
                weak = profile.get("weak_topics") or []
                material_id = (
                    weak[0].get("material_id") if weak else None
                )
                st.session_state["quiz_prefill"] = {
                    "material_id": material_id,
                    "practice_weak": True,
                }
                st.session_state["nav_override"] = "Generate Quiz"
                st.rerun()

    study = st.session_state.get("topic_study")

    if study:
        st.divider()
        st.subheader(f"📘 Learn: {study.get('topic')}")
        st.markdown(study.get("excerpt_markdown", ""))

        if st.button("Close topic notes"):
            st.session_state.pop("topic_study", None)
            st.rerun()

    st.divider()
    st.markdown("""
    ### Quick actions
    - Open **Quiz History** to review past attempts
    - Use **Practice weak topics** on Generate Quiz
    - Check **Profile** to update your display name
    """)
