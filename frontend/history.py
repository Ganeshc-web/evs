import json
import streamlit as st

from database.db import get_attempt_by_id, get_attempts


def render_history(user_id, role="student"):

    st.title("🕒 Quiz History")
    st.write("Reopen any past attempt to review mistakes.")

    attempts = get_attempts(user_id)

    if not attempts:
        st.info("No quiz attempts yet.")
        return

    labels = {}

    for row in attempts:
        attempt_id = row[0]
        chapter = row[4]
        score = row[10]
        created = row[13]
        labels[
            f"#{attempt_id} · {chapter} · {score:.0f}% · {created}"
        ] = attempt_id

    selected = st.selectbox("Select attempt", list(labels.keys()))
    attempt_id = labels[selected]

    if st.button("Open attempt review"):
        row = get_attempt_by_id(attempt_id, user_id=user_id)

        if not row:
            st.error("Attempt not found.")
            return

        questions = json.loads(row[11])
        answers = json.loads(row[12])

        st.session_state["quiz_result"] = {
            "questions": questions,
            "answers": answers,
            "correct": row[9],
            "material_id": row[2],
            "user_id": row[1],
            "from_history": True,
        }

        st.session_state["nav_override"] = "Quiz Results"
        st.rerun()
