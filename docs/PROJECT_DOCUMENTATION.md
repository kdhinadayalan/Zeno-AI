# ZENO AI — MCA Final-Year Project Documentation

**Title:** ZENO AI – An Intelligent Personal and Business Executive Assistant Using a Collaborative Multi-Agent Architecture  

## 1. Problem Statement & Motivation
Knowledge workers, students, and small business teams switch constantly across fragmented applications for chat, document reading, lecture recording, slide creation, web research, task tracking, and financial oversight. Standalone chatbots lack structured orchestration, citation traceability, user-controlled approval boundaries, and bilingual Tamil/English educational support.

## 2. Proposed Architecture & Novelty
ZENO AI unifies a **React Web Application**, a **Kotlin Jetpack Compose Android Application**, and a **FastAPI Multi-Agent Backend** backed by PostgreSQL (`pgvector`) / SQLite:
- **Central Manager Agent:** Classifies user intent and dispatches *only the minimum required specialist agents* (`Research`, `Document`, `Presentation`, `Education`, `Business`, `Project`, `Finance`, `Memory`, `Automation`, `Communication`, `Meeting Intelligence`), logging execution traces and token usage.
- **ZENO Listen & Explain:** Captures consent-confirmed meetings, seminars, and lectures (EN / TA / TA-EN), produces timestamped editable transcripts with uncertain-segment markers, 13-part summaries, **7 Simple Explanation Modes**, automatic study notes with MCQs, transcript-grounded Q&A, and DOCX/PDF/TXT export.
- **Deterministic & Permission-First Boundaries:** Financial calculations (net cash, burn rate, runway) execute in deterministic Python functions rather than LLM guesswork. Sensitive automation actions enter a human-in-the-loop `approvals` queue and require explicit confirmation + backend re-validation before execution.
- **Provider-Independent & Zero-Budget Friendly:** Abstracted across Google AI Studio free tier, Groq free tier, and a complete offline deterministic fallback so all core capabilities work even without external paid keys.

## 3. Modules Implemented
1. **Authentication, RBAC & Audit Logs** (`/api/auth/*`, `/api/organizations/*`, `/api/audit-logs`)
2. **AI Chat & Voice Assistant** (Web Speech API + Android `SpeechRecognizer` / `TextToSpeech` in EN & Tamil)
3. **Manager Agent & 11 Specialist Agents** (`app/orchestration/manager.py`, `app/agents/specialists.py`)
4. **Document Intelligence & Vector RAG** (`PyMuPDF`, `python-docx`, `python-pptx`, `openpyxl`, chunking + cosine similarity)
5. **Research Studio** (Wikipedia + DuckDuckGo free endpoints with URL & access-date citations)
6. **Presentation Studio** (Slide outlines, speaker notes & `.pptx` export)
7. **ZENO Listen & Explain** (Recording/upload, transcription, 7 explanation modes, study notes, Q&A, DOCX/PDF/TXT export)
8. **Tasks, Business & Deterministic Finance** (Kanban board, project KPIs, income/expense/runway math)
9. **Memory & Human-in-the-Loop Approvals** (Transparent user memory CRUD & approval execution gate)

## 4. Known Limitations & Future Scope
- When no external STT key (`GROQ_API_KEY`) or local Whisper model is configured, uploaded binary audio files store securely with a `pending_stt_configuration` notice rather than fabricating speech; live microphone dictation via browser Web Speech / Android `SpeechRecognizer` works immediately without keys.
- Video audio-track extraction without `ffmpeg` on the host relies on Groq Whisper's media support or transcript upload; installing `ffmpeg` + `faster-whisper` locally enables offline audio/video transcription.
- Always-listening background wake-word detection is intentionally excluded for privacy, battery, and explicit-consent safety.
