from rag.vector_store import (
    collection,
    generate_embeddings
)


def retrieve_chunks(
    query,
    user_id,
    material_id,
    chapter=None,
    top_k=8
):

    query_embedding = generate_embeddings(
        [query]
    )[0]

    filters = [

        {
            "user_id": str(user_id)
        },

        {
            "material_id": str(material_id)
        }

    ]

    if chapter:

        filters.append({

            "chapter": chapter

        })

    where = {

        "$and": filters

    }

    results = collection.query(

        query_embeddings=[query_embedding],

        n_results=top_k,

        where=where

    )

    documents = results["documents"][0]

    metadatas = results["metadatas"][0]

    retrieved = []

    for document, metadata in zip(
        documents,
        metadatas
    ):

        retrieved.append({

            "text": document,

            "chapter": metadata["chapter"],

            "page": metadata["page"]

        })

    return retrieved


def retrieve_full_syllabus(
    user_id,
    material_id,
    chapters
):

    all_chunks = []

    for chapter in chapters:

        chunks = retrieve_chunks(

            query=f"Important concepts, definitions, "
                  f"examples and key facts from {chapter}",

            user_id=user_id,

            material_id=material_id,

            chapter=chapter,

            top_k=3

        )

        all_chunks.extend(chunks)

    return all_chunks