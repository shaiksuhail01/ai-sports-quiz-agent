# 🏆 AI-Powered Sports Quiz Generation Agent

An AI-powered sports quiz application that generates factually grounded multiple-choice questions using **Retrieval-Augmented Generation (RAG)**.

The application combines historical sports knowledge from **ChromaDB**, recent information from **web search**, and **Google Gemini** to generate interactive sports quizzes.

## Features

- Select a sport: Cricket, Football, Tennis, Badminton, or Basketball
- Select difficulty: Easy, Medium, or Hard
- Generate 5 multiple-choice questions
- Instant answer validation with explanations
- Score and quiz progress tracking
- Add 5 more questions using **More Questions**
- Avoid previously generated questions
- End the quiz and view the final score
- Regenerate a fresh quiz with score reset
- Historical knowledge retrieval using ChromaDB
- Recent information retrieval using web search
- View the retrieved RAG context used for generation



## Architecture

The application follows a Retrieval-Augmented Generation (RAG) pipeline:

```text
                         User
                           |
                           v
                 Select Sport + Difficulty
                           |
                           v
                 Generate Quiz Request
                           |
              +------------+------------+
              |                         |
              v                         v
          ChromaDB                  Web Search
     Historical Knowledge        Recent Information
              |                         |
              +------------+------------+
                           |
                           v
                  Combined RAG Context
                           |
                           v
                     Google Gemini
                           |
                           v
                 Structured Quiz JSON
                           |
                           v
                 Streamlit Dashboard
                           |
              +------------+------------+
              |            |            |
              v            v            v
         Answer Quiz   More Questions  End Quiz
              |
              v
          Score Tracking
```


## Technology Stack

- **Python** – Core programming language
- **Streamlit** – Interactive web dashboard
- **ChromaDB** – Persistent vector database
- **Sentence Transformers / Embeddings** – Semantic representation of sports knowledge
- **DDGS Web Search** – Retrieval of recent sports information
- **Google Gemini API** – AI-powered quiz generation
- **Pydantic** – Structured response validation
- **python-dotenv** – Environment variable management

---

## Project Structure

```text
sports-quiz-agent/
│
├── data/
│   └── sports_facts.json
│
├── src/
│   ├── config.py
│   ├── database.py
│   ├── search.py
│   └── generator.py
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Setup and Run

### 1. Clone the repository

```bash
git clone https://github.com/shaiksuhail01/ai-sports-quiz-agent.git
cd sports-quiz-agent
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

**Windows:**

```bash
venv\Scripts\activate
```

**macOS/Linux:**

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Gemini API Key

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```


### 6. Initialize ChromaDB

```bash
python -m src.database
```

This loads the sports facts from `data/sports_facts.json` into the persistent ChromaDB knowledge base.

### 7. Run the application

```bash
streamlit run app.py
```

Open the displayed local URL, usually:

```text
http://localhost:8501
```

## RAG Flow

1. Historical sports facts are stored in `sports_facts.json`.
2. These facts are indexed in ChromaDB using vector embeddings.
3. ChromaDB retrieves relevant historical knowledge for the selected sport.
4. Web search retrieves recent sports information.
5. Both sources are combined into a RAG context.
6. Gemini generates grounded multiple-choice questions from the retrieved context.
7. Streamlit displays the quiz and manages answers, scoring, more questions, and quiz completion.



```text
Historical Sports Data
        |
        v
     ChromaDB
        |
        +-------------------+
                            |
Recent Information         |
        |                   |
        v                   |
    Web Search              |
        |                   |
        +---------+---------+
                  |
                  v
             RAG Context
                  |
                  v
            Google Gemini
                  |
                  v
        Structured Quiz Output
                  |
                  v
        Interactive Streamlit UI
```

## Additional Features

Beyond the core assignment requirements, the application includes:

- Instant answer validation
- Answer locking after first selection
- Live score tracking
- More Questions functionality
- Duplicate-question reduction
- End Quiz with final scoreboard
- Quiz regeneration with score reset
- RAG context viewer

## Run Again

After the first-time setup, you only need:

```bash
venv\Scripts\activate
streamlit run app.py
```

---
