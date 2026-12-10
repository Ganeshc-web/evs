import json

from google import genai

from config.settings import (
    GEMINI_API_KEY,
    GEMINI_MODEL
)

from rag.retriever import retrieve_chunks

client = genai.Client(api_key=GEMINI_API_KEY)


def suggest_focus_areas(profile, audience="student"):

    weak_topics = profile.get("weak_topics", [])[:8]
    samples = profile.get("mistake_samples", [])[:12]

    if not weak_topics and not samples:
        return {
            "summary": "Not enough quiz data yet.",
            "attention_needed": [],
            "practice_questions": [],
        }

    prompt = f"""
You are an education coach for EcoQuiz AI.

Audience: {audience}

WEAK TOPIC STATS (accuracy %):
{json.dumps(weak_topics, indent=2)}

RECENT MISTAKES:
{json.dumps(samples, indent=2)}

Return ONLY valid JSON:
{{
  "summary": "2 short sentences",
  "attention_needed": [
    {{
      "topic": "topic name",
      "why": "why this needs attention",
      "action": "what to study next",
      "priority": "high|medium|low"
    }}
  ],
  "practice_questions": [
    {{
      "topic": "topic name",
      "question": "short practice question",
      "hint": "one-line hint"
    }}
  ]
}}

Rules:
- Focus on lowest accuracy / most wrong answers.
- Keep text short and actionable.
- Suggest 3-5 attention items and 3-5 practice questions.
- Do not invent unrelated topics.
"""

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )

    return json.loads(response.text)


def explain_wrong_answer(question, student_answer, context_chunks):

    context = "\n\n".join(
        f"Page {chunk.get('page')}: {chunk.get('text')}"
        for chunk in context_chunks[:4]
    ) or "No extra PDF context found."

    options = question.get("options", {})
    correct = question.get("answer")

    prompt = f"""
A student missed this MCQ. Using ONLY the PDF context,
give a short learning tip.

QUESTION: {question.get('question')}
OPTIONS: {json.dumps(options)}
CORRECT: {correct} - {options.get(correct, '')}
STUDENT ANSWER: {student_answer} - {options.get(student_answer, '')}
TOPIC: {question.get('chapter')}
PAGE: {question.get('source_page')}

PDF CONTEXT:
{context}

Return ONLY valid JSON:
{{
  "quick_tip": "1-2 sentence why the correct answer is right",
  "common_confusion": "1 sentence about the likely mix-up",
  "study_focus": "what part of the topic to revise",
  "view_more_title": "short topic title for study"
}}
"""

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )

    return json.loads(response.text)


def get_topic_study_pack(
    user_id,
    material_id,
    topic,
    question_text=None
):

    query = (
        f"Key concepts, definitions and examples about {topic}"
    )

    if question_text:
        query = f"{query}. Related to: {question_text}"

    chunks = retrieve_chunks(
        query=query,
        user_id=user_id,
        material_id=material_id,
        chapter=None if topic == "Full Syllabus" else topic,
        top_k=5
    )

    if not chunks and topic:
        chunks = retrieve_chunks(
            query=query,
            user_id=user_id,
            material_id=material_id,
            chapter=None,
            top_k=5
        )

    excerpt = "\n\n".join(
        f"**Page {chunk['page']} · {chunk['chapter']}**\n"
        f"{chunk['text'][:700]}"
        for chunk in chunks
    )

    return {
        "topic": topic,
        "chunks": chunks,
        "excerpt_markdown": excerpt or "No matching PDF notes found.",
    }
