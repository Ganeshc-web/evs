import json
import time

import streamlit as st

from database.db import (
    get_materials,
    get_previous_questions,
    save_attempt,
    suggest_difficulty,
    build_mistake_profile,
)

from rag.retriever import (
    retrieve_chunks,
    retrieve_full_syllabus,
    retrieve_weak_topics,
)

from rag.quiz_generator import (
    AGE_GROUPS,
    GRADE_LEVELS,
    generate_quiz,
)

from rag.learning_coach import (
    explain_wrong_answer,
    get_topic_study_pack,
)


def _material_label(row):
    shared = " · shared" if len(row) > 4 and row[4] else ""
    return f"{row[1]} (ID: {row[0]}{shared})"


def render_quiz(user_id):

    st.title("📝 Generate Quiz")

    materials = get_materials(user_id)

    if not materials:
        st.warning(
            "No study material available. Upload a PDF or "
            "ask your admin to assign one."
        )
        return

    # Prefill from coach / weak-topic CTA
    prefill = st.session_state.pop("quiz_prefill", None)

    material_options = {
        _material_label(row): row
        for row in materials
    }

    default_material_index = 0

    if prefill and prefill.get("material_id"):
        for i, row in enumerate(materials):
            if row[0] == prefill["material_id"]:
                default_material_index = i
                break

    selected_material = st.selectbox(
        "Select Study Material",
        list(material_options.keys()),
        index=default_material_index
    )

    material = material_options[selected_material]
    material_id = material[0]
    chapters = json.loads(material[2])

    practice_mode = st.checkbox(
        "Practice weak topics (retake from mistakes)",
        value=bool(prefill and prefill.get("practice_weak")),
        help=(
            "Builds a quiz from chapters where you scored "
            "lowest, skipping previously asked questions."
        )
    )

    scope = "Chapter-wise Quiz"
    selected_chapter = None

    if not practice_mode:
        scope = st.selectbox(
            "Quiz Type",
            ["Chapter-wise Quiz", "Full Syllabus Quiz"],
            index=(
                0 if not prefill or prefill.get("chapter")
                else 1
            )
        )

        if scope == "Chapter-wise Quiz":
            chapter_default = 0
            if prefill and prefill.get("chapter") in chapters:
                chapter_default = chapters.index(
                    prefill["chapter"]
                )

            selected_chapter = st.selectbox(
                "Select Chapter",
                chapters,
                index=chapter_default
            )
    else:
        scope = "Weak Topic Practice"
        profile = build_mistake_profile(user_id)
        weak = [
            t for t in profile.get("weak_topics", [])
            if t.get("material_id") == material_id
            and t.get("wrong", 0) > 0
        ]

        if prefill and prefill.get("chapter"):
            selected_topics = [prefill["chapter"]]
            st.info(
                f"Focused practice on: {prefill['chapter']}"
            )
        elif weak:
            topic_names = [t["topic"] for t in weak[:5]]
            selected_topics = st.multiselect(
                "Weak topics to practice",
                topic_names,
                default=topic_names[:3]
            )
        else:
            selected_topics = []
            st.warning(
                "No weak topics found for this material yet. "
                "Take a normal quiz first."
            )

    col_grade, col_age = st.columns(2)

    with col_grade:
        grade_level = st.selectbox(
            "Class / Standard",
            GRADE_LEVELS,
            index=7,
            help=(
                "Used to set vocabulary and thinking level "
                "for Easy / Medium / Hard questions."
            )
        )

    with col_age:
        age_group = st.selectbox(
            "Age Group",
            AGE_GROUPS,
            index=2,
            help=(
                "Used with class/standard to decide how "
                "hard each question should feel."
            )
        )

    suggested, suggest_reason = suggest_difficulty(user_id)
    difficulty_options = ["Easy", "Medium", "Hard"]
    suggested_index = difficulty_options.index(suggested)

    use_adaptive = st.checkbox(
        "Use adaptive difficulty suggestion",
        value=True,
        help=suggest_reason
    )

    st.caption(suggest_reason)

    difficulty = st.selectbox(
        "Difficulty Level",
        difficulty_options,
        index=suggested_index if use_adaptive else 1,
        help=(
            "Easy = recall, Medium = understanding, "
            "Hard = application/analysis — tuned to "
            "class and age."
        )
    )

    number_of_questions = st.slider(
        "Number of Questions",
        min_value=5,
        max_value=20,
        value=10
    )

    exam_mode = st.checkbox(
        "Timed exam mode",
        value=False
    )

    time_limit_sec = None

    if exam_mode:
        minutes = st.slider(
            "Time limit (minutes)",
            min_value=5,
            max_value=60,
            value=15
        )
        time_limit_sec = minutes * 60

    if st.button("Generate Quiz"):
        with st.spinner(
            "Retrieving PDF content and generating "
            "grounded questions..."
        ):
            try:
                if practice_mode:
                    if not selected_topics:
                        st.error("Select at least one weak topic.")
                        return

                    chunks = retrieve_weak_topics(
                        user_id,
                        material_id,
                        selected_topics
                    )
                    previous = get_previous_questions(
                        user_id,
                        material_id
                    )
                    selected_chapter = ", ".join(selected_topics)

                elif scope == "Chapter-wise Quiz":
                    chunks = retrieve_chunks(
                        query=(
                            f"Important concepts and facts "
                            f"from {selected_chapter}"
                        ),
                        user_id=user_id,
                        material_id=material_id,
                        chapter=selected_chapter,
                        top_k=10
                    )
                    previous = get_previous_questions(
                        user_id,
                        material_id,
                        chapter=selected_chapter
                    )
                else:
                    chunks = retrieve_full_syllabus(
                        user_id,
                        material_id,
                        chapters
                    )
                    previous = get_previous_questions(
                        user_id,
                        material_id
                    )

                if not chunks:
                    st.error(
                        "No relevant content found in the PDF "
                        "for this selection."
                    )
                    return

                questions = generate_quiz(
                    chunks,
                    difficulty,
                    number_of_questions,
                    grade_level=grade_level,
                    age_group=age_group,
                    previous_questions=previous
                )

            except Exception as exc:
                st.error(
                    f"Quiz generation failed: {exc}. "
                    "Check your API key and try again."
                )
                return

            if not questions:
                st.error(
                    "No grounded questions could be generated "
                    "from the PDF. Try a broader chapter or "
                    "fewer questions."
                )
                return

            if len(questions) < number_of_questions:
                st.warning(
                    f"Generated {len(questions)} unique "
                    f"PDF-based questions "
                    f"(requested {number_of_questions}) "
                    f"to avoid repeats and invented content."
                )

            st.session_state["active_quiz"] = {
                "questions": questions,
                "material_id": material_id,
                "scope": scope,
                "chapter": selected_chapter,
                "difficulty": difficulty,
                "grade_level": grade_level,
                "age_group": age_group,
                "timed": exam_mode,
                "time_limit_sec": time_limit_sec,
                "started_at": time.time() if exam_mode else None,
            }

    quiz = st.session_state.get("active_quiz")

    if quiz:
        st.caption(
            f"Class: {quiz.get('grade_level', '—')} · "
            f"Age: {quiz.get('age_group', '—')} · "
            f"Difficulty: {quiz.get('difficulty', '—')}"
        )
        render_questions(user_id, quiz)


def render_questions(user_id, quiz):

    questions = quiz["questions"]
    timed = quiz.get("timed")
    limit = quiz.get("time_limit_sec")
    started = quiz.get("started_at")

    st.subheader("Your Quiz")

    time_up = False

    if timed and started and limit:
        remaining = int(limit - (time.time() - started))

        if remaining <= 0:
            time_up = True
            st.error("Time is up — submit your answers now.")
        else:
            mins, secs = divmod(remaining, 60)
            st.warning(f"Time left: {mins:02d}:{secs:02d}")
            st.caption("Refresh / interact to update the timer.")

    with st.form("quiz_form"):
        answers = []

        for index, question in enumerate(questions):
            st.markdown(
                f"### Q{index + 1}. {question['question']}"
            )

            source = question.get("source_page")

            if source is not None:
                st.caption(
                    f"Based on PDF page {source}"
                    + (
                        f" · {question.get('chapter')}"
                        if question.get("chapter")
                        else ""
                    )
                )

            options = question["options"]

            selected = st.radio(
                "Choose your answer:",
                list(options.keys()),
                format_func=lambda x, opts=options: (
                    f"{x}. {opts[x]}"
                ),
                key=f"question_{index}",
                index=None,
                disabled=time_up
            )

            answers.append(selected)

        submitted = st.form_submit_button("Submit Quiz")

    force_submit = False

    if time_up:
        force_submit = st.button("Force submit (time up)")

    if submitted or force_submit:

        correct = 0

        for question, answer in zip(questions, answers):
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
            correct_answers=correct,
            grade_level=quiz.get("grade_level"),
            age_group=quiz.get("age_group"),
            timed=bool(quiz.get("timed")),
            time_limit_sec=quiz.get("time_limit_sec")
        )

        st.session_state["quiz_result"] = {
            "questions": questions,
            "answers": answers,
            "correct": correct,
            "material_id": quiz["material_id"],
            "user_id": user_id,
        }

        st.session_state.pop("active_quiz", None)
        st.rerun()


def render_results(user_id=None):

    result = st.session_state.get("quiz_result")

    if not result:
        st.info("Submit a quiz or open one from History.")
        return

    st.title("🎯 Quiz Results")

    questions = result["questions"]
    answers = result["answers"]
    correct = result["correct"]
    material_id = result.get("material_id")
    owner_id = result.get("user_id") or user_id
    total = len(questions) or 1
    score = (correct / total) * 100

    st.metric("Your Score", f"{score:.1f}%")
    st.success(f"You scored {correct} out of {len(questions)}!")

    for index, question in enumerate(questions):
        st.markdown(
            f"### Q{index + 1}. {question['question']}"
        )

        student_answer = answers[index]
        correct_answer = question["answer"]

        if student_answer == correct_answer:
            st.success("Correct answer!")
            st.write(
                "Correct answer:",
                question["options"][correct_answer]
            )
            st.info(question["explanation"])
        else:
            st.error("Incorrect answer.")
            st.write(
                "Correct answer:",
                question["options"][correct_answer]
            )

            if student_answer:
                st.write(
                    "Your answer:",
                    question["options"].get(
                        student_answer,
                        student_answer
                    )
                )

            st.info(question["explanation"])

            topic = question.get("chapter") or "General Content"
            tip_key = f"wrong_tip_{index}"

            st.caption(
                f"Quick note: revise **{topic}** — "
                f"your answer didn’t match the PDF-backed concept."
            )

            tip_col, more_col, practice_col = st.columns(3)

            with tip_col:
                if st.button(
                    "AI explain mistake",
                    key=f"ai_tip_btn_{index}"
                ):
                    with st.spinner("Preparing tip..."):
                        chunks = []
                        if owner_id and material_id:
                            chunks = retrieve_chunks(
                                query=question.get(
                                    "question",
                                    topic
                                ),
                                user_id=owner_id,
                                material_id=material_id,
                                chapter=(
                                    None
                                    if topic == "Full Syllabus"
                                    else topic
                                ),
                                top_k=3
                            )

                        try:
                            st.session_state[tip_key] = (
                                explain_wrong_answer(
                                    question,
                                    student_answer,
                                    chunks
                                )
                            )
                        except Exception:
                            st.session_state[tip_key] = {
                                "quick_tip": question.get(
                                    "explanation",
                                    "Review this topic in your PDF."
                                ),
                                "common_confusion": (
                                    "This concept is easy to mix up."
                                ),
                                "study_focus": topic,
                                "view_more_title": topic,
                            }

            with more_col:
                if owner_id and material_id and st.button(
                    f"View more · {topic}",
                    key=f"view_more_{index}"
                ):
                    pack = get_topic_study_pack(
                        user_id=owner_id,
                        material_id=material_id,
                        topic=topic,
                        question_text=question.get("question"),
                    )
                    st.session_state["result_topic_study"] = pack

            with practice_col:
                if material_id and st.button(
                    "Practice this topic",
                    key=f"practice_{index}"
                ):
                    st.session_state["quiz_prefill"] = {
                        "material_id": material_id,
                        "chapter": topic,
                        "practice_weak": True,
                    }
                    st.session_state["nav_override"] = "Generate Quiz"
                    st.rerun()

            tip = st.session_state.get(tip_key)

            if tip:
                st.warning(
                    f"**Quick tip:** {tip.get('quick_tip', '')}"
                )
                st.caption(tip.get("common_confusion", ""))
                st.caption(
                    f"Study focus: {tip.get('study_focus', topic)}"
                )

        source = question.get("source_page")

        if source is not None:
            st.caption(
                f"Source: PDF page {source}"
                + (
                    f" · {question.get('chapter')}"
                    if question.get("chapter")
                    else ""
                )
            )

    study = st.session_state.get("result_topic_study")

    if study:
        st.divider()
        st.subheader(f"📘 Learn this topic: {study.get('topic')}")
        st.markdown(study.get("excerpt_markdown", ""))

        if st.button("Close topic notes", key="close_result_topic"):
            st.session_state.pop("result_topic_study", None)
            st.rerun()
