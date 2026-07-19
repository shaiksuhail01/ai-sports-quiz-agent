import json

from google import genai
from pydantic import BaseModel

from src.config import GEMINI_API_KEY, validate_config
from src.database import query_historic_facts
from src.search import get_live_news_context


# =========================================================
# Structured Response Models
# =========================================================

class QuizOptions(BaseModel):
    A: str
    B: str
    C: str
    D: str


class QuizQuestion(BaseModel):
    question: str
    options: QuizOptions
    correct_answer: str
    explanation: str


class QuizResponse(BaseModel):
    sport: str
    difficulty: str
    questions: list[QuizQuestion]


# =========================================================
# RAG Context Retrieval
# =========================================================

def build_rag_context(sport):
    """
    Retrieve diverse historical knowledge from ChromaDB
    using multiple semantic queries and combine it with
    recent web-search information.
    """

    # -----------------------------------------------------
    # Multiple Semantic Retrieval Queries
    # -----------------------------------------------------

    retrieval_queries = [
        (
            f"{sport} history origins important "
            f"historical milestones"
        ),
        (
            f"{sport} championships tournaments "
            f"winners major competitions"
        ),
        (
            f"{sport} famous players records "
            f"achievements statistics"
        ),
        (
            f"{sport} rules terminology formats "
            f"important facts"
        )
    ]

    all_historic_facts = []

    # -----------------------------------------------------
    # Retrieve from each knowledge area
    # -----------------------------------------------------

    for query in retrieval_queries:

        facts = query_historic_facts(
            sport=sport,
            query_text=query,
            n_results=5
        )

        for fact in facts:

            # Deduplicate retrieved documents.

            if fact not in all_historic_facts:

                all_historic_facts.append(
                    fact
                )

    # Keep the context sufficiently rich without
    # unnecessarily increasing the prompt size.

    historic_facts = (
        all_historic_facts[:12]
    )

    # -----------------------------------------------------
    # Format Historical Context
    # -----------------------------------------------------

    if historic_facts:

        historical_context = "\n".join(
            f"- {fact}"
            for fact in historic_facts
        )

    else:

        historical_context = (
            "No relevant historical facts "
            "were retrieved."
        )

    # -----------------------------------------------------
    # Retrieve Recent Web Information
    # -----------------------------------------------------

    web_context = get_live_news_context(
        sport_name=sport,
        max_results=6
    )

    # -----------------------------------------------------
    # Build Combined RAG Context
    # -----------------------------------------------------

    combined_context = (
        "=== HISTORICAL KNOWLEDGE FROM CHROMADB ===\n"
        f"{historical_context}\n\n"

        "=== RECENT INFORMATION FROM WEB SEARCH ===\n"
        f"{web_context}"
    )

    return combined_context
    """
    Retrieve relevant historical sports knowledge from
    ChromaDB and recent information from live web search.

    Both sources are combined into a single grounded
    context that is supplied to Gemini.
    """

    # -----------------------------------------------------
    # ChromaDB Retrieval
    # -----------------------------------------------------

    db_query = (
        f"{sport} history championships tournaments "
        f"rules records achievements"
    )

    historic_facts = query_historic_facts(
        sport=sport,
        query_text=db_query,
        n_results=3
    )

    if historic_facts:

        historical_context = "\n".join(
            f"- {fact}"
            for fact in historic_facts
        )

    else:

        historical_context = (
            "No relevant historical facts were retrieved."
        )

    # -----------------------------------------------------
    # Live Web Search
    # -----------------------------------------------------

    web_context = get_live_news_context(
        sport_name=sport,
        max_results=3
    )

    # -----------------------------------------------------
    # Combined RAG Context
    # -----------------------------------------------------

    combined_context = (
        "=== HISTORICAL KNOWLEDGE FROM CHROMADB ===\n"
        f"{historical_context}\n\n"
        "=== RECENT INFORMATION FROM WEB SEARCH ===\n"
        f"{web_context}"
    )

    return combined_context


# =========================================================
# Quiz Validation
# =========================================================

def validate_quiz_data(
    quiz_data,
    sport,
    difficulty
):
    """
    Validate the Gemini-generated quiz before sending
    it to the Streamlit UI.

    Each generation batch must contain exactly
    five valid multiple-choice questions.
    """

    questions = quiz_data.get(
        "questions"
    )

    if not isinstance(
        questions,
        list
    ):

        raise ValueError(
            "Quiz response does not contain "
            "a valid questions list."
        )

    # Every generation request must produce exactly
    # five questions. Additional batches are appended
    # by app.py when More Questions is selected.

    if len(questions) != 5:

        raise ValueError(
            f"Expected exactly 5 questions, "
            f"but received {len(questions)}."
        )

    for index, question in enumerate(
        questions,
        start=1
    ):

        required_fields = [
            "question",
            "options",
            "correct_answer",
            "explanation"
        ]

        # -------------------------------------------------
        # Required Fields
        # -------------------------------------------------

        for field in required_fields:

            if field not in question:

                raise ValueError(
                    f"Question {index} is missing "
                    f"the field: {field}"
                )

        # -------------------------------------------------
        # Question Validation
        # -------------------------------------------------

        if not question["question"].strip():

            raise ValueError(
                f"Question {index} contains "
                "an empty question."
            )

        # -------------------------------------------------
        # Options Validation
        # -------------------------------------------------

        options = question[
            "options"
        ]

        if not isinstance(
            options,
            dict
        ):

            raise ValueError(
                f"Question {index} does not "
                "contain valid answer options."
            )

        if set(options.keys()) != {
            "A",
            "B",
            "C",
            "D"
        }:

            raise ValueError(
                f"Question {index} must contain "
                "exactly A, B, C, and D options."
            )

        # Make sure options are not empty.

        for option_letter, option_text in (
            options.items()
        ):

            if not str(
                option_text
            ).strip():

                raise ValueError(
                    f"Question {index}, option "
                    f"{option_letter} is empty."
                )

        # -------------------------------------------------
        # Correct Answer Validation
        # -------------------------------------------------

        if question[
            "correct_answer"
        ] not in {
            "A",
            "B",
            "C",
            "D"
        }:

            raise ValueError(
                f"Question {index} has an invalid "
                "correct answer."
            )

        # -------------------------------------------------
        # Explanation Validation
        # -------------------------------------------------

        if not question[
            "explanation"
        ].strip():

            raise ValueError(
                f"Question {index} contains "
                "an empty explanation."
            )

    # Ensure metadata always matches the user's
    # actual selection.

    quiz_data["sport"] = sport

    quiz_data[
        "difficulty"
    ] = difficulty

    return quiz_data


# =========================================================
# Build Exclusion Context
# =========================================================

def build_exclusion_context(
    exclude_questions
):
    """
    Convert previously generated questions into prompt
    context so Gemini avoids repeating them when the
    user requests More Questions.

    The first generation has no exclusions.
    """

    if not exclude_questions:

        return (
            "No previous questions have been generated. "
            "Generate a fresh set of 5 questions."
        )

    formatted_questions = "\n".join(
        f"{index}. {question}"
        for index, question in enumerate(
            exclude_questions,
            start=1
        )
    )

    return (
        "The following questions have already been used "
        "in the current quiz session:\n\n"
        f"{formatted_questions}\n\n"
        "Do NOT repeat these questions. "
        "Do NOT ask the same fact using slightly "
        "different wording."
    )


# =========================================================
# Complete RAG Quiz Generation Pipeline
# =========================================================

def compile_quiz_data(
    sport,
    difficulty,
    exclude_questions=None
):
    """
    Complete AI-powered quiz generation pipeline.

    Steps:

    1. Validate Gemini configuration.

    2. Retrieve historical sports knowledge
       from ChromaDB.

    3. Retrieve recent sports information
       using live web search.

    4. Combine retrieved information into
       grounded RAG context.

    5. Include previously generated questions
       as exclusions when More Questions is used.

    6. Send the grounded prompt to Gemini.

    7. Receive structured JSON quiz data.

    8. Validate all generated questions.

    9. Return the quiz and RAG context.
    """

    # -----------------------------------------------------
    # Validate Configuration
    # -----------------------------------------------------

    validate_config()

    # -----------------------------------------------------
    # Retrieve RAG Context
    # -----------------------------------------------------

    context = build_rag_context(
        sport
    )

    # -----------------------------------------------------
    # Build Previous-Question Exclusion Context
    # -----------------------------------------------------

    exclusion_context = (
        build_exclusion_context(
            exclude_questions
        )
    )

    # -----------------------------------------------------
    # Gemini Client
    # -----------------------------------------------------

    client = genai.Client(
        api_key=GEMINI_API_KEY
    )

    # -----------------------------------------------------
    # Grounded Generation Prompt
    # -----------------------------------------------------

    prompt = f"""
You are an expert sports quiz generation agent.

Your task is to create an engaging and factually
accurate multiple-choice sports quiz.

SPORT:
{sport}

DIFFICULTY:
{difficulty}


============================================================
GENERATION REQUIREMENTS
============================================================

1. Generate exactly 5 NEW multiple-choice questions.

2. Every question must contain exactly four options:

   A
   B
   C
   D

3. Exactly one option must be correct.

4. The correct_answer field must contain only one
   letter:

   A, B, C, or D.

5. Every question must contain a short explanation
   explaining why the answer is correct.

6. Match the requested difficulty level:

   Easy:
   Well-known facts and straightforward questions.

   Medium:
   Requires moderate sports knowledge.

   Hard:
   More detailed records, tournaments, achievements,
   historical events, or less obvious sports facts.

7. Keep questions concise, clear, and engaging for
   social-media audiences.


============================================================
GROUNDING RULES
============================================================

1. Generate questions ONLY from the retrieved context
   supplied below.

2. Do not invent, assume, or hallucinate facts.

3. Every correct answer must be directly supported by
   the retrieved context.

4. Every explanation must also be directly supported
   by the retrieved context.

5. Never create a question whose correct answer cannot
   be verified from the retrieved context.

6. If web-search information is vague, incomplete,
   contradictory, or insufficient, prefer clearly
   supported ChromaDB historical knowledge.

7. Do not use outside knowledge that is not represented
   in the retrieved context.


============================================================
DIVERSITY AND DUPLICATE PREVENTION
============================================================

{exclusion_context}

IMPORTANT:

- Do not repeat any previously generated question.

- Do not paraphrase a previous question while testing
  exactly the same fact.

- Try to cover different facts, records, players,
  teams, tournaments, achievements, or events whenever
  the retrieved context supports them.

- The 5 questions generated in this batch must also be
  unique from one another.


============================================================
RETRIEVED RAG CONTEXT
============================================================

{context}

============================================================

Return exactly 5 grounded and unique quiz questions
using the required structured response format.
"""

    # -----------------------------------------------------
    # Generate Structured Quiz
    # -----------------------------------------------------

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
        config={
            "response_mime_type":
                "application/json",

            "response_schema":
                QuizResponse,

            "temperature":
                0.7
        }
    )

    # -----------------------------------------------------
    # Empty Response Check
    # -----------------------------------------------------

    if not response.text:

        raise ValueError(
            "Gemini returned an empty response."
        )

    # -----------------------------------------------------
    # Parse JSON
    # -----------------------------------------------------

    try:

        quiz_data = json.loads(
            response.text
        )

    except json.JSONDecodeError as error:

        print(
            "\nRaw Gemini Response:\n"
        )

        print(
            response.text
        )

        raise ValueError(
            "Gemini returned invalid structured JSON."
        ) from error

    # -----------------------------------------------------
    # Validate Generated Quiz
    # -----------------------------------------------------

    quiz_data = validate_quiz_data(
        quiz_data=quiz_data,
        sport=sport,
        difficulty=difficulty
    )

    # -----------------------------------------------------
    # Extra Duplicate Safety Check
    # -----------------------------------------------------

    if exclude_questions:

        normalized_existing = {
            question.strip().lower()
            for question in exclude_questions
        }

        for question in quiz_data[
            "questions"
        ]:

            normalized_new = (
                question["question"]
                .strip()
                .lower()
            )

            if (
                normalized_new
                in normalized_existing
            ):

                raise ValueError(
                    "Gemini generated a duplicate "
                    "question. Please try generating "
                    "more questions again."
                )

    # -----------------------------------------------------
    # Return Result
    # -----------------------------------------------------

    return quiz_data, context


# =========================================================
# Local Testing
# =========================================================

if __name__ == "__main__":

    # -----------------------------------------------------
    # Test Initial 5 Questions
    # -----------------------------------------------------

    quiz, context = compile_quiz_data(
        sport="Cricket",
        difficulty="Medium"
    )

    print(
        "\nGenerated Quiz:\n"
    )

    print(
        json.dumps(
            quiz,
            indent=2,
            ensure_ascii=False
        )
    )

    print(
        "\nContext Used:\n"
    )

    print(
        context
    )

    # -----------------------------------------------------
    # Optional More Questions Test
    # -----------------------------------------------------

    previous_questions = [
        question["question"]
        for question in quiz[
            "questions"
        ]
    ]

    print(
        "\nGenerating 5 More Questions...\n"
    )

    more_quiz, more_context = (
        compile_quiz_data(
            sport="Cricket",
            difficulty="Medium",
            exclude_questions=(
                previous_questions
            )
        )
    )

    print(
        json.dumps(
            more_quiz,
            indent=2,
            ensure_ascii=False
        )
    )