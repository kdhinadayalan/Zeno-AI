# ZENO AI — Intelligent Personal & Business Executive Assistant

**Project Title:** ZENO AI – An Intelligent Personal and Business Executive Assistant Using a Collaborative Multi-Agent Architecture (MCA Final-Year Project)

ZENO AI combines a **FastAPI backend**, a **React + TypeScript + Tailwind CSS web workspace**, and a **Kotlin + Jetpack Compose Android application** connected to the same authenticated user account, database, and multi-agent orchestrator.

---

## Core Capabilities
- **Collaborative Multi-Agent Orchestrator:** Central Manager Agent routes requests selectively across 11 specialist agents (Research, Document, Presentation, Education, Business, Project Management, Finance, Memory, Automation, Communication, and Meeting Intelligence).
- **ZENO Listen & Explain:** Record live meetings/lectures or upload audio/video; bilingual transcription (English, Tamil, Tamil-English mixed); structured meeting intelligence; 7 Simple Explanation Modes (Simple English, Tamil, Bilingual, Beginner, With Examples, Technical Terms, Topic-by-Topic); Automatic Study Notes & MCQs; timestamped Q&A; and DOCX/PDF/TXT export.
- **Document & Presentation Intelligence (RAG):** Upload PDF, DOCX, PPTX, XLSX, TXT; retrieve cited passages; generate slide-by-slide explanations and downloadable `.pptx` decks.
- **Business, Project & Finance Assistant:** Kanban tasks, overdue alerts, deterministic Python financial metrics (income, expense, burn, runway), and human-in-the-loop approval workflows.
- **Provider-Independent AI & Zero-Budget Friendly:** Supports Google AI Studio free tier, Groq free tier, or runs completely offline with a built-in deterministic fallback when no API key is configured.

---

## Repository Structure

```text
zeno/
├── android-app/          # Kotlin + Jetpack Compose Android client
├── web-app/              # React + TypeScript + Tailwind + Vite web client
├── backend/              # Python + FastAPI + SQLAlchemy + Multi-Agent Core
├── docs/                 # Architecture, DB Schema, Wireframes, DFD/UML, Reports
├── scripts/              # Dev startup & verification scripts
├── docker-compose.yml    # PostgreSQL + pgvector + Backend + Web containers
├── .env.example          # Environment template (no real secrets)
└── README.md
```

---

## Quick Start (Local Development)

### 1. Backend
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Web App
```powershell
cd web-app
npm install
npm run dev
```

### 3. Android App
Open `android-app/` in Android Studio or build via Gradle wrapper (`.\gradlew.bat assembleDebug`). Point `BASE_URL` to `http://10.0.2.2:8000/api/` on the Android Emulator or your PC LAN IP on a physical device.

---

## Phase Progress Tracker

- [x] **Phase 1:** Project setup, architecture, free-tier analysis, DB schema, wireframes, folder structure
- [x] **Phase 2:** Database schema, migrations, authentication, RBAC & audit logs
- [x] **Phase 3:** Web UI & Android UI foundation
- [x] **Phase 4:** Provider-independent AI chat & model integration
- [x] **Phase 5:** Manager Agent & specialist-agent routing
- [x] **Phase 6:** Document upload, parsing & RAG
- [x] **Phase 7:** Research & Presentation modules
- [x] **Phase 8:** ZENO Listen & Explain (recording, transcription, summaries, study notes, export)
- [x] **Phase 9:** Business, Project Management & Finance modules
- [x] **Phase 10:** Voice interaction & Memory Agent
- [x] **Phase 11:** Security hardening, unit/integration testing & optimization
- [x] **Phase 12:** Diagrams (Architecture, DFD 0/1/2, UML), test report & deployment documentation
