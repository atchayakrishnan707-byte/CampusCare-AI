# CampusCare AI — AI-Powered College Student Customer Support System

CampusCare AI is a full-stack, Retrieval-Augmented Generation (RAG) student customer-support platform built with **React**, **FastAPI**, **SQLite**, and the **Google Gemini API** (`google-genai`).

Unlike generic chatbots, CampusCare AI embeds a structured college FAQ knowledge base, computes cosine similarity against incoming student questions, retrieves the most relevant verified FAQ records, and generates answers strictly grounded in those retrieved records. If no sufficiently relevant FAQ is found, it directs the student to official college support.

---

## Architecture & RAG Pipeline

1. **Knowledge Base (`backend/app/data/faqs.json`)**: 36 structured FAQs across 9 campus support categories (Admissions & Eligibility, College Fees & Payments, Examination Schedules & Results, Academic Regulations, Hostel Facilities, Library Services, Transportation, Scholarships, and Department & Administrative Support).
2. **Document Preparation & Embedding (`RAGService`)**: Combines each FAQ's category, question, answer, keywords, and office contact into a structured document, generates embeddings via Gemini (`gemini-embedding-001`), and caches them locally in `backend/app/data/faq_embeddings.json` (auto-rebuilt if FAQs or model change).
3. **Query Embedding & Cosine Similarity**: Embeds the student's question (`RETRIEVAL_QUERY`), computes cosine similarity against all FAQ vectors, and selects top-K matches above `SIMILARITY_THRESHOLD` (default `0.52`).
4. **Grounded Generation & Safe Fallback**: Passes retrieved FAQ context + question to Gemini (`gemini-3.5-flash-lite`) with strict grounding instructions. If no FAQ meets the similarity threshold, returns a safe fallback directing the student to CampusCare Student Support.
5. **SQLite Persistence**: Stores chat sessions and messages (including retrieved source FAQs and similarity scores) in `backend/campuscare.db`.

---

## Project Structure

```text
College-AI-Customer-Support/
├── backend/
│   ├── app/
│   │   ├── data/faqs.json
│   │   ├── routes/
│   │   │   ├── chat.py
│   │   │   ├── faqs.py
│   │   │   └── health.py
│   │   ├── services/
│   │   │   ├── chat_service.py
│   │   │   ├── faq_service.py
│   │   │   ├── gemini_service.py
│   │   │   └── rag_service.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── main.py
│   │   └── models.py
│   ├── tests/test_rag_and_api.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── public/index.html
│   └── src/
│       ├── api/client.js
│       ├── components/
│       │   ├── ChatbotWorkspace.js
│       │   ├── FAQKnowledgeBase.js
│       │   ├── Icons.js
│       │   ├── LandingPage.js
│       │   ├── Navbar.js
│       │   └── SupportDirectory.js
│       ├── styles/campuscare.css
│       └── App.js
├── .gitignore
└── README.md
```

---

## Setup & Execution

### 1. Backend Setup (FastAPI + Gemini)

```powershell
cd backend
.\venv\Scripts\activate
pip install -r requirements.txt
```

Configure your Gemini API key in `backend/.env` (copy from `backend/.env.example`):

```env
GEMINI_API_KEY=your_actual_google_gemini_api_key
```

Start the FastAPI server:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Interactive API docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/api/health`

### 2. Frontend Setup (React)

In a new terminal:

```powershell
cd frontend
npm install
npm start
```

The React app runs at `http://localhost:3000` and communicates with the FastAPI backend at `http://localhost:8000` (configurable via `REACT_APP_API_URL`).

---

## Running Tests

### Backend Tests (pytest)

```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -v
```

### Frontend Production Build

```powershell
cd frontend
npm run build
```

---

## Key API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Database, FAQ count, embedding index, and Gemini config status |
| `GET` | `/api/faqs` | List FAQs with optional `category` and `search` query params |
| `GET` | `/api/faqs/categories` | List all 9 FAQ categories and entry counts |
| `GET` | `/api/faqs/suggested` | Get suggested starter questions |
| `POST` | `/api/chat` | Run RAG pipeline on a student question and persist to SQLite |
| `GET` | `/api/chat/sessions` | List saved chat sessions |
| `GET` | `/api/chat/history/{session_id}` | Get chronological messages for a session |
| `DELETE` | `/api/chat/history/{session_id}` | Delete a specific chat session |
| `DELETE` | `/api/chat/history` | Clear all saved chat history |
