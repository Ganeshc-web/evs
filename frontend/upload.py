import streamlit as st

from rag.pdf_processor import process_pdf

from rag.vector_store import store_chunks

from database.db import save_material


def render_upload(user_id):

    st.title("📚 Upload Study Material")

    st.write(
        "Upload your environmental science textbook "
        "or syllabus in PDF format."
    )

    uploaded_file = st.file_uploader(

        "Choose a PDF",

        type=["pdf"]

    )

    if uploaded_file:

        if st.button("Process PDF"):

            with st.spinner(
                "Extracting and processing PDF..."
            ):

                file_bytes = uploaded_file.getvalue()

                chunks, chapters = process_pdf(
                    file_bytes
                )

                if not chunks:

                    st.error(
                        "No readable text found in the PDF."
                    )

                    return

                material_id = save_material(

                    user_id,

                    uploaded_file.name,

                    chapters

                )

                store_chunks(

                    chunks,

                    user_id,

                    material_id

                )

                st.success(
                    "Study material processed successfully!"
                )

                st.write("Detected Chapters:")

                for chapter in chapters:

                    st.write("📖", chapter)

                st.session_state["material_id"] = material_id