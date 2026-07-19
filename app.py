import streamlit as st

from src.database import setup_and_populate_db
from src.generator import compile_quiz_data


# =========================================================
# Page Configuration
# =========================================================

st.set_page_config(
    page_title="AI-Powered Sports Quiz Generator",
    page_icon="🏆",
    layout="centered"
)


# =========================================================
# Application Constants
# =========================================================

SPORTS = [
    "Cricket",
    "Football",
    "Tennis",
    "Badminton",
    "Basketball"
]

DIFFICULTIES = [
    "Easy",
    "Medium",
    "Hard"
]

QUESTIONS_PER_BATCH = 5

MAX_QUESTIONS = 20


# =========================================================
# Knowledge Base Initialization
# =========================================================

@st.cache_resource
def initialize_knowledge_base():
    """
    Initialize and populate the persistent ChromaDB
    knowledge base once when the application starts.
    """

    return setup_and_populate_db()


initialize_knowledge_base()


# =========================================================
# Session State Initialization
# =========================================================

DEFAULT_SESSION_VALUES = {

    # Current quiz data
    "quiz_data": None,

    # Retrieved RAG context
    "rag_context": None,

    # Selected quiz settings
    "generated_sport": None,
    "generated_difficulty": None,

    # Used to create fresh Streamlit widget keys
    "quiz_version": 0,

    # Stores locked answers:
    #
    # {
    #     0: "B",
    #     1: "A"
    # }
    #
    "locked_answers": {},

    # Whether current quiz session has ended
    "quiz_ended": False,

    # Stores previous completed/regenerated quiz result
    "previous_result": None
}


for key, value in DEFAULT_SESSION_VALUES.items():

    if key not in st.session_state:

        st.session_state[key] = value


# =========================================================
# Helper: Generate Fresh Quiz
# =========================================================

def generate_quiz(
    sport,
    difficulty
):
    """
    Generate a completely fresh quiz session.

    This resets:
    - answers
    - current score
    - quiz-ended state

    The generated quiz begins with five questions.
    """

    quiz_data, rag_context = (
        compile_quiz_data(
            sport=sport,
            difficulty=difficulty
        )
    )

    st.session_state.quiz_data = (
        quiz_data
    )

    st.session_state.rag_context = (
        rag_context
    )

    st.session_state.generated_sport = (
        sport
    )

    st.session_state.generated_difficulty = (
        difficulty
    )

    # Incrementing the version creates completely
    # fresh Streamlit widget keys.
    st.session_state.quiz_version += 1

    # Reset current quiz answers.
    st.session_state.locked_answers = {}

    # New quiz is active.
    st.session_state.quiz_ended = False


# =========================================================
# Helper: Calculate Score
# =========================================================

def calculate_score():
    """
    Calculate quiz statistics using only locked
    first-attempt answers.
    """

    quiz_data = (
        st.session_state.quiz_data
    )

    if not quiz_data:

        return {
            "score": 0,
            "correct": 0,
            "incorrect": 0,
            "answered": 0,
            "unanswered": 0,
            "total": 0
        }

    questions = quiz_data.get(
        "questions",
        []
    )

    correct = 0

    incorrect = 0

    for index, question in enumerate(
        questions
    ):

        if (
            index
            not in
            st.session_state.locked_answers
        ):

            continue

        selected_answer = (
            st.session_state
            .locked_answers[index]
        )

        correct_answer = (
            question["correct_answer"]
        )

        if (
            selected_answer
            == correct_answer
        ):

            correct += 1

        else:

            incorrect += 1

    answered = (
        correct + incorrect
    )

    total = len(
        questions
    )

    unanswered = (
        total - answered
    )

    return {
        "score": correct,
        "correct": correct,
        "incorrect": incorrect,
        "answered": answered,
        "unanswered": unanswered,
        "total": total
    }


# =========================================================
# Helper: Store First Answer
# =========================================================

def lock_answer(
    question_index,
    widget_key
):
    """
    Store only the user's FIRST answer.

    Once stored, later reruns cannot overwrite it.
    This guarantees accurate quiz scoring.
    """

    # If already answered, never overwrite it.

    if (
        question_index
        in st.session_state.locked_answers
    ):

        return

    selected_answer = (
        st.session_state.get(
            widget_key
        )
    )

    if not selected_answer:

        return

    # Radio value begins with:
    #
    # "A. ..."
    # "B. ..."
    #
    # Store only the answer letter.

    selected_letter = (
        selected_answer[0]
    )

    st.session_state.locked_answers[
        question_index
    ] = selected_letter


# =========================================================
# Helper: Add More Questions
# =========================================================

def add_more_questions():
    """
    Generate five additional questions while preserving:

    - Existing questions
    - Existing locked answers
    - Current score

    Existing question text is sent to Gemini so that
    duplicate questions can be avoided.
    """

    if not st.session_state.quiz_data:

        return

    existing_questions = (
        st.session_state
        .quiz_data
        .get(
            "questions",
            []
        )
    )

    current_total = len(
        existing_questions
    )

    if current_total >= MAX_QUESTIONS:

        return

    # -----------------------------------------------------
    # Collect Existing Questions for Duplicate Prevention
    # -----------------------------------------------------

    excluded_questions = [

        question["question"]

        for question
        in existing_questions

    ]

    # -----------------------------------------------------
    # Generate Another Batch
    # -----------------------------------------------------

    new_quiz_data, new_context = (
        compile_quiz_data(

            sport=(
                st.session_state
                .generated_sport
            ),

            difficulty=(
                st.session_state
                .generated_difficulty
            ),

            exclude_questions=(
                excluded_questions
            )
        )
    )

    new_questions = (
        new_quiz_data.get(
            "questions",
            []
        )
    )

    # -----------------------------------------------------
    # Respect Maximum Question Limit
    # -----------------------------------------------------

    remaining_slots = (
        MAX_QUESTIONS
        - current_total
    )

    new_questions = (
        new_questions[
            :remaining_slots
        ]
    )

    # -----------------------------------------------------
    # Append New Questions
    # -----------------------------------------------------

    st.session_state.quiz_data[
        "questions"
    ].extend(
        new_questions
    )

    # Keep latest retrieved context visible
    # in the RAG expander.

    st.session_state.rag_context = (
        new_context
    )


# =========================================================
# Helper: Save Current Quiz Result
# =========================================================

def save_current_result(
    status
):
    """
    Save the current quiz score before ending or
    regenerating the quiz.
    """

    if not st.session_state.quiz_data:

        return

    stats = calculate_score()

    st.session_state.previous_result = {

        "sport":
            st.session_state
            .generated_sport,

        "difficulty":
            st.session_state
            .generated_difficulty,

        "score":
            stats["score"],

        "correct":
            stats["correct"],

        "incorrect":
            stats["incorrect"],

        "answered":
            stats["answered"],

        "unanswered":
            stats["unanswered"],

        "total":
            stats["total"],

        "status":
            status
    }


# =========================================================
# Header
# =========================================================

st.title(
    "🏆 AI-Powered Sports Quiz Generator"
)

st.write(
    "Generate engaging and factually grounded sports "
    "quizzes using AI, ChromaDB knowledge retrieval, "
    "and live web search."
)


# =========================================================
# Sidebar Controls
# =========================================================

st.sidebar.header(
    "Quiz Settings"
)

sport_choice = (
    st.sidebar.selectbox(
        "Select Sport",
        SPORTS
    )
)

difficulty_choice = (
    st.sidebar.selectbox(
        "Select Difficulty",
        DIFFICULTIES
    )
)

generate_button = (
    st.sidebar.button(
        "Generate Quiz",
        type="primary",
        use_container_width=True
    )
)

# =========================================================
# Sidebar Quiz Progress
# =========================================================

if (
    st.session_state.quiz_data
    and not st.session_state.quiz_ended
):

    st.sidebar.divider()

    st.sidebar.subheader(
        "📊 Quiz Progress"
    )

    sidebar_stats = calculate_score()

    st.sidebar.metric(
        "Answered",
        (
            f"{sidebar_stats['answered']} / "
            f"{sidebar_stats['total']}"
        )
    )

    st.sidebar.metric(
        "Current Score",
        sidebar_stats["score"]
    )

    st.sidebar.metric(
        "Remaining",
        sidebar_stats["unanswered"]
    )


# =========================================================
# Generate Quiz from Sidebar
# =========================================================

if generate_button:

    # Save current result if a quiz already exists.

    if st.session_state.quiz_data:

        save_current_result(
            status="Regenerated"
        )

    with st.spinner(
        "Retrieving knowledge and "
        "generating your quiz..."
    ):

        try:

            generate_quiz(
                sport=sport_choice,
                difficulty=(
                    difficulty_choice
                )
            )

            st.success(
                "Quiz generated successfully!"
            )

            st.rerun()

        except Exception as error:

            st.error(
                "Unable to generate quiz: "
                f"{error}"
            )


# =========================================================
# Previous Quiz Result
# =========================================================

if st.session_state.previous_result:

    previous = (
        st.session_state
        .previous_result
    )

    with st.expander(
        "📊 Previous Quiz Result"
    ):

        st.write(
            f"**Sport:** "
            f"{previous['sport']}"
        )

        st.write(
            f"**Difficulty:** "
            f"{previous['difficulty']}"
        )

        st.write(
            f"**Score:** "
            f"{previous['score']} / "
            f"{previous['total']}"
        )

        st.write(
            f"**Correct:** "
            f"{previous['correct']}"
        )

        st.write(
            f"**Incorrect:** "
            f"{previous['incorrect']}"
        )

        st.write(
            f"**Unanswered:** "
            f"{previous['unanswered']}"
        )


# =========================================================
# Quiz Display
# =========================================================

if st.session_state.quiz_data:

    quiz_data = (
        st.session_state.quiz_data
    )

    questions = quiz_data.get(
        "questions",
        []
    )

    stats = calculate_score()

    st.divider()

    # -----------------------------------------------------
    # Quiz Header
    # -----------------------------------------------------

    st.subheader(
        f"{st.session_state.generated_sport} Quiz"
    )

    st.caption(
        f"Difficulty: "
        f"{st.session_state.generated_difficulty}"
        f"  •  "
        f"Questions: {len(questions)}"
        f"  •  "
        f"Answered: {stats['answered']}"
    )

    # =====================================================
    # ACTIVE QUIZ
    # =====================================================

    if not st.session_state.quiz_ended:

        for index, question in enumerate(
            questions
        ):

            display_number = (
                index + 1
            )

            st.markdown(
                f"### Question "
                f"{display_number}"
            )

            st.write(
                question[
                    "question"
                ]
            )

            options = (
                question[
                    "options"
                ]
            )

            option_values = [

                f"A. {options['A']}",

                f"B. {options['B']}",

                f"C. {options['C']}",

                f"D. {options['D']}"

            ]

            answer_key = (
                f"answer_"
                f"{st.session_state.quiz_version}_"
                f"{index}"
            )

            # -------------------------------------------------
            # Already Answered → Render Locked
            # -------------------------------------------------

            if (
                index
                in
                st.session_state.locked_answers
            ):

                selected_letter = (
                    st.session_state
                    .locked_answers[
                        index
                    ]
                )

                selected_option = (
                    f"{selected_letter}. "
                    f"{options[selected_letter]}"
                )

                # Render the same radio but disabled.
                # This visually communicates that the
                # first submitted answer is locked.

                st.radio(
                    "Choose your answer:",
                    options=option_values,
                    index=(
                        [
                            "A",
                            "B",
                            "C",
                            "D"
                        ].index(
                            selected_letter
                        )
                    ),
                    key=(
                        f"locked_"
                        f"{st.session_state.quiz_version}_"
                        f"{index}"
                    ),
                    disabled=True
                )

                correct_letter = (
                    question[
                        "correct_answer"
                    ]
                )

                correct_text = (
                    options[
                        correct_letter
                    ]
                )

                # ---------------------------------------------
                # Immediate Feedback
                # ---------------------------------------------

                if (
                    selected_letter
                    == correct_letter
                ):

                    st.success(
                        "Correct! 🎉"
                    )

                else:

                    st.error(
                        "Incorrect."
                    )

                    st.info(
                        f"Correct Answer: "
                        f"{correct_letter}. "
                        f"{correct_text}"
                    )

                st.write(
                    "**Explanation:** "
                    f"{question['explanation']}"
                )

            # -------------------------------------------------
            # Unanswered → Interactive Radio
            # -------------------------------------------------

            else:

                st.radio(
                    "Choose your answer:",
                    options=option_values,
                    index=None,
                    key=answer_key,
                    on_change=lock_answer,
                    args=(
                        index,
                        answer_key
                    )
                )

            st.divider()


        # =====================================================
        # More Questions / End Quiz
        # =====================================================

        st.markdown(
            "### Quiz Actions"
        )

        action_col_1, action_col_2 = (
            st.columns(2)
        )

        current_question_count = (
            len(questions)
        )

        with action_col_1:

            more_questions_button = (
                st.button(
                    "➕ More Questions",
                    use_container_width=True,
                    disabled=(
                        current_question_count
                        >= MAX_QUESTIONS
                    )
                )
            )

        with action_col_2:

            end_quiz_button = (
                st.button(
                    "🏁 End Quiz",
                    type="primary",
                    use_container_width=True
                )
            )


        # =====================================================
        # More Questions
        # =====================================================

        if more_questions_button:

            with st.spinner(
                "Generating 5 more "
                "grounded questions..."
            ):

                try:

                    add_more_questions()

                    st.rerun()

                except Exception as error:

                    st.error(
                        "Unable to generate more "
                        f"questions: {error}"
                    )


        # =====================================================
        # Maximum Question Message
        # =====================================================

        if (
            current_question_count
            >= MAX_QUESTIONS
        ):

            st.info(
                "Maximum 20 questions reached "
                "for this quiz session. "
                "End the quiz or regenerate "
                "a fresh quiz."
            )


        # =====================================================
        # End Quiz
        # =====================================================

        if end_quiz_button:

            save_current_result(
                status="Completed"
            )

            st.session_state.quiz_ended = (
                True
            )

            st.rerun()


    # =========================================================
    # FINAL SCOREBOARD
    # =========================================================

    else:

        stats = calculate_score()

        st.success(
            "🏁 Quiz Completed!"
        )

        st.markdown(
            "## Final Scoreboard"
        )

        # -----------------------------------------------------
        # Main Score
        # -----------------------------------------------------

        st.metric(
            "Final Score",
            (
                f"{stats['score']} / "
                f"{stats['total']}"
            )
        )

        # -----------------------------------------------------
        # Detailed Statistics
        # -----------------------------------------------------

        score_col_1, score_col_2, score_col_3 = (
            st.columns(3)
        )

        with score_col_1:

            st.metric(
                "✅ Correct",
                stats["correct"]
            )

        with score_col_2:

            st.metric(
                "❌ Incorrect",
                stats["incorrect"]
            )

        with score_col_3:

            st.metric(
                "➖ Unanswered",
                stats["unanswered"]
            )


        # -----------------------------------------------------
        # Percentage
        # -----------------------------------------------------

        if stats["total"] > 0:

            percentage = (
                stats["score"]
                / stats["total"]
            ) * 100

        else:

            percentage = 0

        st.write(
            f"**Score Percentage:** "
            f"{percentage:.1f}%"
        )

        st.progress(
            percentage / 100
        )


        # -----------------------------------------------------
        # Performance Message
        # -----------------------------------------------------

        if percentage >= 80:

            st.success(
                "Excellent performance! 🏆"
            )

        elif percentage >= 60:

            st.info(
                "Good job! Keep improving. 👏"
            )

        elif percentage >= 40:

            st.warning(
                "Nice attempt. Keep practicing!"
            )

        else:

            st.warning(
                "Keep learning and try again!"
            )


        # =====================================================
        # Answer Review
        # =====================================================

        with st.expander(
            "📝 Review Answers"
        ):

            for index, question in enumerate(
                questions
            ):

                display_number = (
                    index + 1
                )

                st.markdown(
                    f"**Question "
                    f"{display_number}:** "
                    f"{question['question']}"
                )

                correct_letter = (
                    question[
                        "correct_answer"
                    ]
                )

                correct_text = (
                    question[
                        "options"
                    ][
                        correct_letter
                    ]
                )

                selected_letter = (
                    st.session_state
                    .locked_answers
                    .get(
                        index
                    )
                )

                if selected_letter:

                    selected_text = (
                        question[
                            "options"
                        ][
                            selected_letter
                        ]
                    )

                    st.write(
                        f"Your Answer: "
                        f"{selected_letter}. "
                        f"{selected_text}"
                    )

                    if (
                        selected_letter
                        == correct_letter
                    ):

                        st.success(
                            "Correct"
                        )

                    else:

                        st.error(
                            "Incorrect"
                        )

                else:

                    st.warning(
                        "Not Answered"
                    )

                st.write(
                    f"Correct Answer: "
                    f"{correct_letter}. "
                    f"{correct_text}"
                )

                st.write(
                    "**Explanation:** "
                    f"{question['explanation']}"
                )

                st.divider()


        # =====================================================
        # Regenerate After End Quiz
        # =====================================================

        if st.button(
            "🔄 Start Fresh Quiz",
            type="primary",
            use_container_width=True
        ):

            with st.spinner(
                "Generating a fresh quiz..."
            ):

                try:

                    save_current_result(
                        status="Completed"
                    )

                    generate_quiz(
                        sport=(
                            st.session_state
                            .generated_sport
                        ),
                        difficulty=(
                            st.session_state
                            .generated_difficulty
                        )
                    )

                    st.rerun()

                except Exception as error:

                    st.error(
                        "Unable to generate fresh "
                        f"quiz: {error}"
                    )


    # =========================================================
    # Regenerate Active Quiz
    # =========================================================

    if (
        not
        st.session_state.quiz_ended
    ):

        st.divider()

        if st.button(
            "🔄 Regenerate Quiz",
            use_container_width=True
        ):

            with st.spinner(
                "Saving current score and "
                "generating a fresh quiz..."
            ):

                try:

                    # Save result from current section
                    # before resetting.

                    save_current_result(
                        status="Regenerated"
                    )

                    generate_quiz(
                        sport=(
                            st.session_state
                            .generated_sport
                        ),
                        difficulty=(
                            st.session_state
                            .generated_difficulty
                        )
                    )

                    st.rerun()

                except Exception as error:

                    st.error(
                        "Unable to regenerate quiz: "
                        f"{error}"
                    )


    # =========================================================
    # RAG Context
    # =========================================================

    with st.expander(
        "🔍 View Retrieved Knowledge "
        "(RAG Context)"
    ):

        st.caption(
            "This is the retrieved information "
            "used to ground the generated quiz."
        )

        st.code(
            st.session_state.rag_context,
            language="text"
        )


# =========================================================
# Empty State
# =========================================================

else:

    st.info(
        "Select a sport and difficulty level "
        "from the sidebar, then click Generate Quiz."
    )