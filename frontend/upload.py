import streamlit as st

from rag.pdf_processor import process_pdf
from rag.vector_store import store_chunks
from database.db import (
    assign_material,
    get_admin_materials,
    get_all_students,
    get_assignments_for_material,
    save_material,
)


def render_upload(user_id, role="student"):

    st.title("📚 Upload Study Material")

    if role == "admin":
        st.write(
            "Upload a syllabus PDF once, then assign it "
            "to students from the library below."
        )
    else:
        st.write(
            "Upload your environmental science textbook "
            "or syllabus in PDF format."
        )

    uploaded_file = st.file_uploader(
        "Choose a PDF",
        type=["pdf"]
    )

    share_with_class = False

    if role == "admin" and uploaded_file:
        share_with_class = st.checkbox(
            "Mark as shared class material",
            value=True
        )

    if uploaded_file and st.button("Process PDF"):
        with st.spinner("Extracting and processing PDF..."):
            file_bytes = uploaded_file.getvalue()
            chunks, chapters = process_pdf(file_bytes)

            if not chunks:
                st.error(
                    "No readable text found in the PDF. "
                    "Try a text-based PDF (not a scan)."
                )
                return

            material_id = save_material(
                user_id,
                uploaded_file.name,
                chapters,
                is_shared=share_with_class if role == "admin" else False
            )

            store_chunks(chunks, user_id, material_id)

            if role == "admin" and share_with_class:
                assign_material(material_id, assigned_by=user_id)
                st.success(
                    "Shared material processed and assigned "
                    "to all students."
                )
            else:
                st.success("Study material processed successfully!")

            st.write("Detected Chapters:")
            for chapter in chapters:
                st.write("📖", chapter)

            st.session_state["material_id"] = material_id

    if role == "admin":
        st.divider()
        st.subheader("Shared library & assignments")

        materials = get_admin_materials(user_id)

        if not materials:
            st.info("No materials uploaded yet.")
            return

        options = {
            f"{row[1]} (ID {row[0]})": row
            for row in materials
        }

        selected = st.selectbox(
            "Select material to assign",
            list(options.keys())
        )
        material = options[selected]
        material_id = material[0]

        students = get_all_students()
        student_labels = {
            f"{s[2] or s[1]} ({s[1]})": s[0]
            for s in students
        }

        mode = st.radio(
            "Assign to",
            ["All students", "One student"],
            horizontal=True
        )

        target_student = None

        if mode == "One student":
            if not student_labels:
                st.warning("No students registered yet.")
            else:
                pick = st.selectbox(
                    "Student",
                    list(student_labels.keys())
                )
                target_student = student_labels[pick]

        if st.button("Assign material"):
            if mode == "One student" and target_student is None:
                st.warning("Pick a student first.")
            else:
                assign_material(
                    material_id,
                    assigned_by=user_id,
                    student_id=target_student
                )
                st.success("Assignment saved.")

        assignments = get_assignments_for_material(material_id)

        if assignments:
            st.caption("Current assignments")
            for row in assignments:
                label = row[2] or "All students (class-wide flag)"
                st.write(f"- {label}")
