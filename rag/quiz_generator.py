import json
import re

from google import genai

from config.settings import (
    GEMINI_API_KEY,
    GEMINI_MODEL
)

client = genai.Client(
    api_key=GEMINI_API_KEY
)

GRADE_LEVELS = [
    "1st Standard",
    "2nd Standard",
    "3rd Standard",
    "4th Standard",
    "5th Standard",
    "6th Standard",
    "7th Standard",
    "8th Standard",
    "9th Standard",
    "10th Standard",
    "11th Standard",
    "12th Standard",
]

AGE_GROUPS = [
    "5–7 years",
    "8–10 years",
    "11–13 years",
    "14–16 years",
    "17–18 years",
]


def _normalize_question(text):
    text = (text or "").lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s]", "", text)
    return text


def _difficulty_guide(difficulty, grade_level, age_group):
    grade_band = "middle"

    if grade_level in GRADE_LEVELS[:5]:
        grade_band = "primary"
    elif grade_level in GRADE_LEVELS[5:8]:
        grade_band = "middle"
    else:
        grade_band = "secondary"

    band_rules = {
        "primary": (
            "Use very simple words and short sentences. "
            "Focus on direct recall of facts, names, and "
            "basic definitions from the PDF. Avoid abstract "
            "reasoning and multi-step thinking."
        ),
        "middle": (
            "Use clear school-level language. Mix recall with "
            "understanding and simple application of concepts "
            "from the PDF. Avoid advanced jargon."
        ),
        "secondary": (
            "Use age-appropriate academic language. Include "
            "application, comparison, cause-effect, and "
            "analysis based only on the PDF content."
        ),
    }

    level_rules = {
        "Easy": (
            "Ask direct, single-fact questions. Correct answer "
            "should be clearly stated in the material."
        ),
        "Medium": (
            "Ask questions that need understanding or connecting "
            "two related facts from the material."
        ),
        "Hard": (
            "Ask deeper questions that require careful reading, "
            "inference, or combining several facts from the "
            "material. Still do not invent facts."
        ),
    }

    return (
        f"GRADE / STANDARD: {grade_level}\n"
        f"AGE GROUP: {age_group}\n"
        f"DIFFICULTY LEVEL: {difficulty}\n\n"
        f"GRADE BAND RULES:\n{band_rules[grade_band]}\n\n"
        f"DIFFICULTY RULES:\n{level_rules.get(difficulty, level_rules['Medium'])}"
    )


def _dedupe_questions(questions, previous_questions):
    seen = {
        _normalize_question(q)
        for q in previous_questions
        if q
    }

    unique = []

    for question in questions:
        key = _normalize_question(
            question.get("question", "")
        )

        if not key or key in seen:
            continue

        seen.add(key)
        unique.append(question)

    return unique


def _validate_question(question, allowed_pages):
    required = [
        "question",
        "options",
        "answer",
        "explanation",
        "chapter",
        "source_page",
    ]

    if not all(key in question for key in required):
        return False

    options = question.get("options") or {}

    if set(options.keys()) != {"A", "B", "C", "D"}:
        return False

    answer = question.get("answer")

    if answer not in options:
        return False

    try:
        page = int(question.get("source_page"))
    except (TypeError, ValueError):
        return False

    if allowed_pages and page not in allowed_pages:
        return False

    return True


def generate_quiz(
    retrieved_chunks,
    difficulty,
    number_of_questions,
    grade_level="8th Standard",
    age_group="11–13 years",
    previous_questions=None
):

    previous_questions = previous_questions or []

    context = ""
    allowed_pages = set()

    for chunk in retrieved_chunks:
        page = chunk.get("page")
        allowed_pages.add(page)

        context += (
            f"\nChapter: {chunk['chapter']}\n"
            f"Page: {page}\n"
            f"{chunk['text']}\n"
        )

    previous_block = "None"

    if previous_questions:
        previous_block = "\n".join(
            f"- {text}"
            for text in previous_questions[:80]
        )

    guide = _difficulty_guide(
        difficulty,
        grade_level,
        age_group
    )

    prompt = f"""
You are an expert environmental science educator.

Generate a quiz using ONLY the supplied study material
extracted from an uploaded PDF. Every fact in every
question and every correct answer MUST be directly
supported by that material.

{guide}

NUMBER OF QUESTIONS: {number_of_questions}

STUDY MATERIAL FROM UPLOADED PDF:
{context}

PREVIOUSLY ASKED QUESTIONS (DO NOT REPEAT OR REPHRASE):
{previous_block}

RULES:
1. Generate exactly the requested number of questions.
2. Every question must be an MCQ with exactly four options.
3. There must be exactly one correct answer.
4. Questions, options, and explanations must be factually
   accurate and grounded in the study material above.
5. Do not invent facts, examples, numbers, or definitions
   that are not present in the study material.
6. Do not create duplicate or near-duplicate questions
   within this quiz or against previously asked questions.
7. Match the selected grade/standard, age group, and
   difficulty exactly as described above.
8. For each question, set source_page to the PDF page
   number from the study material that supports the
   correct answer, and set chapter to that chunk's chapter.
9. The explanation must briefly quote or paraphrase the
   supporting line from the PDF.
10. If the material does not contain enough unique
    grounded content, return fewer questions rather than
    inventing content.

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
            "explanation": "Explanation tied to the PDF",
            "chapter": "Chapter name",
            "source_page": 1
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
    questions = data.get("questions", [])

    grounded = [
        question
        for question in questions
        if _validate_question(question, allowed_pages)
    ]

    return _dedupe_questions(
        grounded,
        previous_questions
    )
