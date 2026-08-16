# Skill Bridge — AI Career Guidance, Learning Roadmap & Job Matching Platform

A comprehensive, full-stack AI platform that analyzes developer skills, predicts high-fit technical roles, generates phased learning roadmaps with project milestones, tracks mastery progress, and matches users with real-world job opportunities with AI-driven gap analysis.

---

## 🌟 Key Features

1. **AI Resume & Text Analyzer**
   - Extracts and canonicalizes technical skills using LLM and keyword parsers.
   - Categorizes skills into Languages, Frameworks, Databases, and Tools.

2. **Career Role Predictor & Skill Gap Engine**
   - Scores candidates against 8+ standard career benchmarks (Data Analyst, Backend Developer, Frontend Developer, Data Scientist, ML Engineer, Full Stack, DevOps, Business Analyst).
   - Generates personalized AI fit explanations and prioritized next skills with difficulty ratings.

3. **Phased Roadmap & Learning Progress Tracker**
   - Generates phase-by-phase learning timelines with duration estimates and curated courses (Coursera, freeCodeCamp, official docs).
   - Interactive progress tracker: toggle skill status (`Not Started` ➔ `In Progress` ➔ `Completed`) with real-time completion percentage.

4. **Job Search & Smart AI Matching Engine**
   - Live job listings for Bangalore, India, and global locations (integrated with Adzuna API + local cache with TTL).
   - Computes match percentage based on candidate skills, showing matched strengths and missing requirements with tailored AI application advice.

5. **Context-Aware AI Career Assistant**
   - Chat with an AI career coach that knows your active skills, predicted roles, and roadmap milestones.
   - Provides interview prep questions, portfolio project ideas, and resume optimization tips.

---

## 🚀 Quick Start: How to Run in Your System

### Prerequisites
- **Python 3.11+** installed
- **Node.js** (optional, for frontend dev server)
- **MongoDB** (running locally on port 27017 or MongoDB Atlas URL)
- *(Optional)* **Ollama** installed with `llama3` model (`ollama run llama3`) for local LLM, or **Gemini API Key** in `.env`.

---

### Step 1: Start the Backend (FastAPI)

Open a terminal / PowerShell and run:

```powershell
cd C:\Users\Admin\skillbridge\backend

# Activate virtual environment
.venv\Scripts\activate

# Install dependencies (if not already installed)
pip install -r requirements.txt

# Start the FastAPI server
uvicorn app.main:app --reload --port 8000
```

The API will start at:
- **API Base**: `http://localhost:8000`
- **Interactive Swagger Docs**: `http://localhost:8000/docs`
- **ReDoc Docs**: `http://localhost:8000/redoc`

---

### Step 2: Open the Frontend Dashboard

Open a second terminal / PowerShell:

#### Option A (Direct Browser or Python HTTP Server):
```powershell
cd C:\Users\Admin\skillbridge\frontend

# Serve using Python's built-in server:
python -m http.server 3000
```
Then visit **`http://localhost:3000`** (or double-click `C:\Users\Admin\skillbridge\frontend\index.html` in File Explorer).

#### Option B (Node / Vite):
```powershell
cd C:\Users\Admin\skillbridge\frontend
npx serve . -p 3000
```

---

## 🧪 Running the Automated Test Suite

To verify all 51 unit and integration tests:

```powershell
cd C:\Users\Admin\skillbridge\backend
pytest -v
```

All tests use `mongomock` in-memory isolation and run without needing external network or credentials.

---

## 📁 Project Architecture

```
skillbridge/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app entrypoint & middleware
│   │   ├── config.py                # Environment & settings
│   │   ├── database/
│   │   │   └── mongodb.py           # MongoDB lifecycle & get_db dependency
│   │   ├── models/                  # Document schemas (user, resume, prediction, roadmap, learning_progress)
│   │   ├── schemas/                 # Pydantic request/response models
│   │   ├── routes/                  # API endpoints (auth, resumes, predictions, roadmaps, learning-progress, jobs, ai-chat, health)
│   │   ├── services/                # Business logic (llm_service, prediction_service, roadmap_service, learning_progress_service, job_service, matching_service, auth_service, resume_service)
│   │   └── utils/                   # skill_synonyms.py, security.py, helpers.py
│   ├── tests/                       # 51 pytest test suites
│   ├── requirements.txt
│   └── .env
│
└── frontend/
    ├── index.html                   # Semantic SPA dashboard
    ├── style.css                    # Custom responsive design system
    ├── app.js                       # Client-side routing, API sync, state management
    └── package.json
```

---

## 📡 API Endpoints Summary

| Method | Path | Auth Required | Description |
|---|---|---|---|
| GET | `/api/health` | No | System health check |
| GET | `/api/health/llm` | No | LLM service status (Ollama / Gemini / Fallback) |
| GET | `/api/health/jobs` | No | Job search engine status |
| POST | `/api/auth/register` | No | Register new user |
| POST | `/api/auth/login` | No | Login and receive JWT bearer token |
| GET | `/api/auth/me` | Yes | Get authenticated user profile |
| POST | `/api/resumes` | Yes | Create structured resume |
| GET | `/api/resumes` | Yes | List user resumes |
| POST | `/api/analyze-resume` | Yes | AI parse raw resume text & extract skills |
| POST | `/api/predictions` | Yes | Calculate role matches with AI explanations |
| POST | `/api/predictions/skill-gap`| Yes | Detailed skill gap for a specific role |
| POST | `/api/roadmaps` | Yes | Generate phased learning roadmap |
| GET | `/api/learning-progress/{id}`| Yes | Get or initialize roadmap skill tracker |
| PUT | `/api/learning-progress/{id}/skill`| Yes | Update skill status (`not_started`, `in_progress`, `completed`) |
| GET | `/api/jobs/search` | No | Search job openings with skill extraction |
| GET | `/api/jobs/recommended` | Yes | Get personalized jobs ranked by skill match % |
| POST | `/api/ai/chat` | Yes | Context-aware AI career assistant chat |

---

## 🔐 Environment Variables (`.env`)

```env
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=career_predictor
JWT_SECRET_KEY=your_super_secret_jwt_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# LLM Providers (Optional)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3
GEMINI_API_KEY=your_gemini_api_key_here

# Job Search (Optional - defaults to curated catalog)
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
ADZUNA_COUNTRY=in
```
