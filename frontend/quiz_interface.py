import streamlit as st

from database.db import (
    get_materials,
    save_attempt
)

from rag.retriever import (
    retrieve_chunks,
    retrieve_full_syllabus
)

from rag.quiz_generator import generate_quiz


def render_quiz(user_id):

    st.title("📝 Generate Quiz")

    materials = get_materials(user_id)

    if not materials:

        st.warning(
            "Please upload study material first."
        )

        return

    material_options = {

        f"{row[1]} (ID: {row[0]})": row

        for row in materials

    }

    selected_material = st.selectbox(

        "Select Study Material",

        list(material_options.keys())

    )

    material = material_options[selected_material]

    material_id = material[0]

    import json

    chapters = json.loads(material[2])

    scope = st.selectbox(

        "Quiz Type",

        [

            "Chapter-wise Quiz",

            "Full Syllabus Quiz"

        ]

    )

    selected_chapter = None

    if scope == "Chapter-wise Quiz":

        selected_chapter = st.selectbox(

            "Select Chapter",

            chapters

        )

    difficulty = st.selectbox(

        "Difficulty Level",

        [

            "Easy",

            "Medium",

            "Hard"

        ]

    )

    number_of_questions = st.slider(

        "Number of Questions",

        min_value=5,

        max_value=20,

        value=10

    )

    if st.button("Generate Quiz"):

        with st.spinner(
            "Retrieving content and generating questions..."
        ):

            if scope == "Chapter-wise Quiz":

                chunks = retrieve_chunks(

                    query=f"Important concepts and facts "
                          f"from {selected_chapter}",

                    user_id=user_id,

                    material_id=material_id,

                    chapter=selected_chapter,

                    top_k=10

                )

            else:

                chunks = retrieve_full_syllabus(

                    user_id,

                    material_id,

                    chapters

                )

            if not chunks:

                st.error(
                    "No relevant content found."
                )

                return

            questions = generate_quiz(

                chunks,

                difficulty,

                number_of_questions

            )

            if not questions:

                st.error("No questions generated.")

                return

            st.session_state["active_quiz"] = {

                "questions": questions,

                "material_id": material_id,

                "scope": scope,

                "chapter": selected_chapter,

                "difficulty": difficulty

            }

    quiz = st.session_state.get("active_quiz")

    if quiz:

        render_questions(user_id, quiz)


def render_questions(user_id, quiz):

    questions = quiz["questions"]

    st.subheader("Your Quiz")

    with st.form("quiz_form"):

        answers = []

        for index, question in enumerate(questions):

            st.markdown(
                f"### Q{index + 1}. {question['question']}"
            )

            options = question["options"]

            selected = st.radio(

                "Choose your answer:",

                list(options.keys()),

                format_func=lambda x: (
                    f"{x}. {options[x]}"
                ),

                key=f"question_{index}",

                index=None

            )

            answers.append(selected)

        submitted = st.form_submit_button(
            "Submit Quiz"
        )

    if submitted:

        correct = 0

        for question, answer in zip(
            questions,
            answers
        ):

            if answer == question["answer"]:

                correct += 1

        save_attempt(

            user_id=user_id,

            material_id=quiz["material_id"],

            scope=quiz["scope"],

            chapter=quiz["chapter"] or "Full Syllabus",

            difficulty=quiz["difficulty"],

            questions=questions,

            answers=answers,

            correct_answers=correct

        )

        st.session_state["quiz_result"] = {

            "questions": questions,

            "answers": answers,

            "correct": correct

        }

        st.session_state.pop("active_quiz", None)

        st.rerun()

def render_results():

    result = st.session_state.get("quiz_result")

    if not result:

        return

    st.title("🎯 Quiz Results")

    questions = result["questions"]

    answers = result["answers"]

    correct = result["correct"]

    total = len(questions)

    score = (correct / total) * 100

    st.metric(
        "Your Score",
        f"{score:.1f}%"
    )

    st.success(
        f"You scored {correct} out of {total}!"
    )

    for index, question in enumerate(questions):

        st.markdown(
            f"### Q{index + 1}. {question['question']}"
        )

        student_answer = answers[index]

        correct_answer = question["answer"]

        if student_answer == correct_answer:

            st.success("Correct answer!")

        else:

            st.error("Incorrect answer.")

        st.write(
            "Correct answer:",
            question["options"][correct_answer]
        )

        st.info(
            question["explanation"]
        )