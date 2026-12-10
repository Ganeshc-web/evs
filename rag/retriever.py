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
    """
    Retrieve by material_id (and optional chapter).
    user_id is kept for API compatibility; shared materials
    are readable by any assigned student via material_id.
    """

    query_embedding = generate_embeddings([query])[0]

    filters = [
        {"material_id": str(material_id)}
    ]

    if chapter:
        filters.append({"chapter": chapter})

    where = filters[0] if len(filters) == 1 else {"$and": filters}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    retrieved = []

    for document, metadata in zip(documents, metadatas):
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
            query=(
                f"Important concepts, definitions, "
                f"examples and key facts from {chapter}"
            ),
            user_id=user_id,
            material_id=material_id,
            chapter=chapter,
            top_k=3
        )
        all_chunks.extend(chunks)

    return all_chunks


def retrieve_weak_topics(
    user_id,
    material_id,
    topics,
    top_k_per_topic=4
):

    all_chunks = []
    seen_texts = set()

    for topic in topics:
        chunks = retrieve_chunks(
            query=(
                f"Key facts and explanations for {topic}"
            ),
            user_id=user_id,
            material_id=material_id,
            chapter=None if topic in (
                None,
                "Full Syllabus",
                "General Content",
            ) else topic,
            top_k=top_k_per_topic
        )

        for chunk in chunks:
            key = chunk["text"][:120]
            if key not in seen_texts:
                seen_texts.add(key)
                all_chunks.append(chunk)

    return all_chunks
