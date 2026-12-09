# 🌱 EcoQuiz AI
### AI-Powered Environmental Learning & Quiz Generation Platform

EcoQuiz AI is an AI-powered, RAG-based learning and assessment platform that transforms environmental study materials into personalized quizzes. Students can upload PDF textbooks or study materials and generate chapter-wise or full-syllabus quizzes based entirely on the uploaded content.

The platform also maintains individual student quiz histories and provides a performance dashboard to track learning progress, identify weak areas, and improve academic performance.

---

## 🎯 Project Objectives

- Automate quiz generation from environmental science study materials.
- Enable students to practice chapter-wise and full-syllabus assessments.
- Generate contextually relevant questions using Retrieval-Augmented Generation (RAG).
- Provide customizable quiz difficulty and question counts.
- Maintain individual student quiz histories.
- Analyze student performance through interactive dashboards.
- Encourage personalized and self-paced environmental learning.

---

## ✨ Key Features

### 1. 📚 PDF-Based Study Material Upload
- Upload environmental science textbooks and study materials in PDF format.
- Extract textual content from uploaded documents.
- Automatically identify chapters and organize study material.
- Split extracted content into smaller chunks for efficient retrieval.

### 2. 🧠 RAG-Based Quiz Generation
- Uses Retrieval-Augmented Generation (RAG) to generate context-aware questions.
- Converts document chunks into vector embeddings.
- Stores embeddings in ChromaDB.
- Retrieves relevant content before generating questions using Google Gemini.
- Grounds generated questions in the uploaded study material.

### 3. 📝 Customizable Quiz Generation
Students can customize their quizzes based on their learning requirements.

| Parameter | Available Options |
|---|---|
| Quiz Type | Chapter-wise / Full Syllabus |
| Difficulty | Easy / Medium / Hard |
| Number of Questions | 5–20 |
| Question Format | Multiple Choice Questions (MCQs) |

### 4. 🎯 Interactive Quiz Interface
- Attempt dynamically generated MCQs.
- Receive automatic score calculation.
- View correct answers and explanations after submission.
- Evaluate understanding of individual topics.

### 5. 📊 Student Performance Dashboard
Provides individual performance analytics, including:

- Total quizzes attempted.
- Average quiz score.
- Highest score.
- Total questions attempted.
- Performance trends over time.
- Chapter-wise performance comparison.

### 6. 🕒 Quiz History
- Automatically stores completed quiz attempts.
- Maintains scores, difficulty levels, chapters, questions and submitted answers.
- Displays previous quiz attempts.
- Associates quiz records with individual student accounts.

### 7. 🔐 Student Authentication
- Individual student registration and login.
- Password hashing with salting.
- User-specific study materials and quiz histories.
- Personalized student dashboards.

---

## 🏗️ System Architecture

```text
             STUDENT
                |
                v
         Student Login
                |
                v
        STUDY MATERIAL
          UPLOAD (PDF)
                |
                v
         PDF PROCESSING
                |
                v
         CHAPTER DETECTION
                |
                v
           TEXT CHUNKING
                |
                v
       GEMINI EMBEDDINGS
                |
                v
            CHROMADB
          (Vector Store)
                |
                v
        QUIZ CONFIGURATION
                |
        +-------+--------+
        |                |
        v                v
   Chapter-wise       Full Syllabus
        |                |
        +-------+--------+
                |
                v
         RAG RETRIEVAL
                |
                v
       GOOGLE GEMINI LLM
                |
                v
        MCQ GENERATION
                |
                v
         QUIZ INTERFACE
                |
                v
        SCORE EVALUATION
                |
                v
         SQLITE DATABASE
                |
        +-------+--------+
        |                |
        v                v
    QUIZ HISTORY    PERFORMANCE
                    DASHBOARD
```

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Interactive web application |
| Google Gemini | AI-powered question generation |
| Gemini Embedding | Text embedding generation |
| ChromaDB | Vector database |
| SQLite | Student records and quiz history |
| PyMuPDF | PDF text extraction |
| Plotly | Performance visualization |
| Pandas | Data processing |
| python-dotenv | Environment variable management |

---

## 📂 Project Structure

```text
EcoQuiz-AI/
│
├── app.py
│
├── config/
│   ├── __init__.py
│   └── settings.py
│
├── database/
│   ├── __init__.py
│   └── db.py
│
├── authentication/
│   ├── __init__.py
│   └── auth.py
│
├── rag/
│   ├── __init__.py
│   ├── pdf_processor.py
│   ├── vector_store.py
│   ├── retriever.py
│   └── quiz_generator.py
│
├── frontend/
│   ├── __init__.py
│   ├── dashboard.py
│   ├── upload.py
│   ├── quiz_interface.py
│   └── analytics.py
│
├── data/
│   ├── uploads/
│   ├── chroma_db/
│   └── ecoquiz.db
│
├── .env
├── .env.example
├── .gitignore
└── requirements.txt
```

---

## ⚙️ Installation and Setup

### Prerequisites

Make sure you have installed:

- Python 3.10 or above.
- pip package manager.
- Google Gemini API key.

### Step 1: Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
```

Navigate into the project directory:

```bash
cd EcoQuiz-AI
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate the virtual environment.

**Windows PowerShell:**

```powershell
venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the root directory.

Add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key

GEMINI_MODEL=gemini-3.8-flash

EMBEDDING_MODEL=gemini-embedding-001
```

Get your API key from [Google AI Studio](https://aistudio.google.com/apikey).

**Important:** Never commit your `.env` file or expose your API key publicly.

### Step 5: Run the Application

```bash
streamlit run app.py
```

The application will be available at:

```text
http://localhost:8501
```

---

## 🔄 Working Methodology

EcoQuiz AI follows a Retrieval-Augmented Generation pipeline.

**1. Document Ingestion**

Students upload PDF study materials. PyMuPDF extracts textual content from the documents.

**2. Text Processing**

The extracted content is divided into smaller overlapping chunks. Chapter information and page metadata are associated with the chunks.

**3. Embedding Generation**

Gemini Embedding converts text chunks into numerical vector representations.

**4. Vector Storage**

The generated embeddings and associated metadata are stored in ChromaDB.

**5. Context Retrieval**

When a student requests a quiz, relevant document chunks are retrieved based on the selected chapter or full-syllabus scope.

**6. Question Generation**

The retrieved content is passed to Google Gemini, which generates structured MCQs with four options, correct answers and explanations.

**7. Evaluation and Storage**

Student responses are evaluated automatically. Quiz scores, answers and attempt details are stored in SQLite.

**8. Performance Analytics**

The dashboard retrieves individual student records and visualizes their learning progress.

---

## 📊 Future Enhancements

The following features can further improve EcoQuiz AI:

- **AI-Based Weak Area Detection:** Identify chapters and concepts where students consistently perform poorly.
- **Adaptive Quiz Generation:** Dynamically adjust question difficulty based on previous performance.
- **Incorrect Answer-Based Practice:** Generate targeted quizzes using previously incorrect questions and concepts.
- **OCR Integration:** Support scanned PDFs and image-based study materials.
- **Detailed Quiz Review:** Allow students to revisit previous attempts and understand their mistakes.
- **AI Study Recommendations:** Recommend topics and chapters based on individual performance.
- **Advanced Question Types:** Introduce true/false, fill-in-the-blanks and scenario-based questions.
- **Improved Chapter Detection:** Support different textbook formats and complex document structures.

---

## 🌍 Project Impact

EcoQuiz AI aims to make environmental education more interactive, accessible and personalized.

By combining document-based knowledge retrieval with generative AI and performance analytics, the platform helps students move beyond passive reading towards active learning and continuous self-assessment.

The system also encourages students to engage more deeply with topics such as biodiversity, ecosystems, climate change, natural resources and environmental sustainability.

---

## 👩‍💻 Developed With

Built using Python, Streamlit, Google Gemini and Retrieval-Augmented Generation (RAG).

**EcoQuiz AI – Learn Smarter. Practice Better. Build a Greener Future. 🌱**
