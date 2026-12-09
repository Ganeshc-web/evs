import chromadb

from google import genai

from config.settings import (
    GEMINI_API_KEY,
    EMBEDDING_MODEL,
    CHROMA_DIR
)


client = genai.Client(
    api_key=GEMINI_API_KEY
)


chroma_client = chromadb.PersistentClient(
    path=str(CHROMA_DIR)
)


collection = chroma_client.get_or_create_collection(
    name="ec oquiz_chunks".replace(" ", "")
)


def generate_embeddings(texts):

    response = client.models.embed_content(

        model=EMBEDDING_MODEL,

        contents=texts

    )

    return [
        item.values
        for item in response.embeddings
    ]


def store_chunks(chunks, user_id, material_id):

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    embeddings = generate_embeddings(texts)

    ids = []

    metadatas = []

    for index, chunk in enumerate(chunks):

        ids.append(
            f"{user_id}_{material_id}_{index}"
        )

        metadatas.append({

            "user_id": str(user_id),

            "material_id": str(material_id),

            "chapter": chunk["chapter"],

            "page": chunk["page"]

        })

    collection.upsert(

        ids=ids,

        documents=texts,

        embeddings=embeddings,

        metadatas=metadatas

    )