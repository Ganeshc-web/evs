import json

from google import genai

from config.settings import (
    GEMINI_API_KEY,
    GEMINI_MODEL
)

client = genai.Client(
    api_key=GEMINI_API_KEY
)


def generate_quiz(
    retrieved_chunks,
    difficulty,
    number_of_questions
):

    context = ""

    for chunk in retrieved_chunks:

        context += (

            f"\nChapter: {chunk['chapter']}\n"

            f"Page: {chunk['page']}\n"

            f"{chunk['text']}\n"

        )

    prompt = f"""

You are an expert environmental science educator.

Generate a quiz using ONLY the supplied study material.

DIFFICULTY: {difficulty}

NUMBER OF QUESTIONS: {number_of_questions}

STUDY MATERIAL:

{context}

RULES:

1. Generate exactly the requested number of questions.
2. Every question must be an MCQ.
3. Each question must have exactly four options.
4. There must be exactly one correct answer.
5. Questions must be factually accurate.
6. Do not introduce facts absent from the study material.
7. Avoid duplicate questions.
8. Include a short explanation for each answer.
9. Questions must match the selected difficulty.
10. If the supplied material does not contain enough
    information, do not invent questions.

Return ONLY valid JSON in this format:

{{
    "questions": [

        {{
            "question": "Question text",

            "options": {{

                "A": "Option A",

                "B": "Option B",

                "C": "Option C",

                "D": "Option D"

            }},

            "answer": "A",

            "explanation": "Explanation",

            "chapter": "Chapter name"

        }}

    ]
}}

"""

    response = client.models.generate_content(

        model=GEMINI_MODEL,

        contents=prompt,

        config={

            "response_mime_type": "application/json"

        }

    )

    data = json.loads(response.text)

    return data["questions"]