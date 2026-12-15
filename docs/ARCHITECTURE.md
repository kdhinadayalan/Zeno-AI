# ZENO AI — System Architecture & Free-Tier Strategy

**Project Title:** ZENO AI – An Intelligent Personal and Business Executive Assistant Using a Collaborative Multi-Agent Architecture  
**Version:** 1.0  
**Last Updated:** December 2026  

---

## 1. Executive Architecture Overview

ZENO AI is a unified multi-platform assistant consisting of:

1. **Responsive Web Application** (React 19 + TypeScript + Tailwind CSS + Vite)
2. **Android Application** (Kotlin + Jetpack Compose + Material 3)
3. **Centralized Backend API** (Python 3.13 + FastAPI + SQLAlchemy 2.0 + Pydantic v2)
4. **Relational & Vector Database** (PostgreSQL + `pgvector`, with seamless SQLite + cosine-similarity fallback for zero-dependency local testing on 8 GB RAM laptops)
5. **Provider-Independent AI Integration Layer** (Google AI Studio Gemini free-tier adapter, Groq/OpenAI-compatible adapter, Ollama local optional adapter, and a deterministic offline rule/template fallback when no API key is configured)

### Key Architectural Guarantees
- **Single Source of Truth:** Both Web and Android clients authenticate against the same FastAPI backend, share the same JWT/refresh-token security model, and synchronize conversations, documents, recordings, tasks, and business data in real time.
- **Zero Client-Side Secrets:** Neither the React bundle nor the Android APK ever stores or calls LLM/speech provider API keys directly.
- **Permission-First Execution:** AI models only propose plans or tool invocations; all database mutations, file accesses, tenant checks, and sensitive actions pass through backend RBAC (`OWNER`, `ADMIN`, `MANAGER`, `EMPLOYEE`, `VIEWER`), user-ownership filters, allowlists, and human-in-the-loop approval records.
- **Low-Resource Friendly (i5 / 8 GB RAM / Windows 10):** Heavy inference runs via free-tier hosted APIs when keys are configured, with deterministic NLP/TF-IDF/rule-based fallbacks and lightweight local parsing (`PyMuPDF`, `python-docx`, `python-pptx`, `openpyxl`, `ReportLab`) so development and evaluation run smoothly without GPUs.

---

## 2. Layered System Architecture

```mermaid
flowchart TD
    U[User: Web Browser / Android Device] --> WEB[React + TypeScript + Tailwind Web App]
    U --> AND[Kotlin + Jetpack Compose Android App]

    WEB -->|HTTPS REST / JWT| API[FastAPI Backend Gateway]
    AND -->|HTTPS REST / JWT| API

    API --> AUTH[Auth, RBAC & Tenant Isolation Middleware]
    AUTH --> ORCH[Manager / Orchestrator Agent]

    ORCH --> POLICY[Policy, Allowlist & Approval Gate]
    POLICY --> AGENTS[Specialist Agent Pool]

    subgraph AGENTS[11 Specialist Agents]
        RES[Research Agent]
        DOC[Document Analysis Agent]
        PRES[Presentation Agent]
        EDU[Education Agent]
        BIZ[Business Assistant Agent]
        PROJ[Project Management Agent]
        FIN[Finance Agent]
        MEM[Memory Agent]
        AUTO[Automation Agent]
        COMM[Communication Agent]
        MEET[Meeting / Listen & Explain Agent]
    end

    AGENTS --> AI[Provider-Independent AI Adapter]
    AI --> GEM[Google AI Studio Free Tier]
    AI --> GROQ[Groq / OpenAI-Compatible Free Tier]
    AI --> FALLBACK[Deterministic Offline Fallback Engine]

    AGENTS --> TOOLS[Controlled Backend Tools]
    TOOLS --> PARSE[PyMuPDF / DOCX / PPTX / XLSX]
    TOOLS --> EXPORT[ReportLab PDF / python-docx / TXT]
    TOOLS --> STT[Speech Adapter: Groq Whisper / faster-whisper / Web Speech / Android SpeechRecognizer]
    TOOLS --> SEARCH[Web Search: DuckDuckGo / Wikipedia Free APIs]

    API --> DB[(PostgreSQL + pgvector / SQLite Dev)]
    API --> FILES[(Private Per-User File & Recording Storage)]
    API --> AUDIT[(Audit Logs & API Usage Telemetry)]
```

---

## 3. Free-Tier Services & Hardware Constraints Analysis

*(Checked against 2026 provider policies — never assume permanent free availability)*

| Capability | Primary Free Option | Current Free-Tier Limits & Caveats | Zero-Key / Offline Fallback |
|---|---|---|---|
| **Primary LLM** | Google AI Studio (`gemini-2.5-flash` / `gemini-3-flash-preview` / `gemini-3.5-flash-lite`) | No credit card required; ~5–15 RPM depending on model, strict TPM/RPD per Google Cloud project; free tier prompts may be used by Google for model improvement — avoid sensitive PII. | Built-in **Deterministic Fallback Provider**: extractive Q&A, keyword/TF-IDF summarization, rule-based intent routing, and structured templates so every endpoint works without keys. |
| **Secondary / Fast LLM** | Groq Cloud Free Tier or OpenRouter `:free` models | Per-minute and daily request caps; subject to change or deprecation. | Same `LLMProvider` abstraction switches providers via `.env` (`AI_PROVIDER=gemini|groq|openai_compatible|offline`). |
| **Audio Transcription (STT)** | 1. Android `SpeechRecognizer` (on-device/free)<br>2. Web Speech API (`SpeechRecognition`)<br>3. Groq `whisper-large-v3-turbo` free tier | Groq Whisper free tier: ~10 RPM, 100 RPD, 30 min/hr, 2 hr/day, max 100 MB/file. Browser Web Speech API works in Chromium browsers for live dictation. | Optional lightweight local `faster-whisper` (`tiny`/`base` int8 CPU) when installed, plus manual transcript upload/paste & editing so Listen & Explain always remains testable. |
| **Text-to-Speech (TTS)** | Android `TextToSpeech` + Browser `window.speechSynthesis` | 100% free, zero API quota, works offline on Android/desktop OS voices (including `ta-IN` Tamil and `en-IN`/`en-US` where OS voice packs exist). | Text response fallback when speech synthesis is unavailable. |
| **Web Research** | DuckDuckGo HTML/Instant + Wikipedia REST API + arXiv API | No API key required; rate-limited on aggressive scraping. | Explicit source-unavailable message + local knowledge/document RAG fallback. |
| **Document Parsing & Export** | `PyMuPDF`, `python-docx`, `python-pptx`, `openpyxl`, `ReportLab` | 100% open-source, runs locally on CPU with <100 MB RAM. | Native Python text/CSV/Markdown fallback. |
| **Database & Vectors** | PostgreSQL 16 + `pgvector` (Docker) | Free open-source self-hosted; ~300 MB RAM in Docker. | SQLite + JSON vector column + NumPy/pure-Python cosine similarity for instant zero-Docker startup on 8 GB Windows laptops. |

### Features That Work 100% Without Paid or External APIs
1. User registration, login, JWT authentication, RBAC, and audit logging.
2. Full project, task, reminder, and organization management.
3. Deterministic Finance Agent calculations (income, expense, net cash flow, burn rate, runway, completion rate).
4. Document upload, validation, PDF/DOCX/PPTX/XLSX/TXT text extraction, chunking, and keyword/semantic retrieval.
5. Local DOCX, PDF (ReportLab), and TXT document export in Listen & Explain.
6. Live microphone recording (Web MediaRecorder / Android AudioRecord), Web Speech / Android SpeechRecognizer live dictation, transcript editing, search, and Q&A grounded in transcript segments.
7. Approval workflows (proposal -> permission check -> user approve/reject -> execution -> audit log).
8. Offline deterministic summarization, study-note extraction, and agent routing fallback when no external AI key is configured.

---

## 4. Multi-Agent Architecture

### Central Manager / Orchestrator Agent
1. Receives user prompt + conversation history + attached document/recording IDs + language preference (`en`, `ta`, `ta-en`, `auto`).
2. Classifies intent and selects **only the minimum specialist agents required** (e.g., simple greeting -> direct assistant; PDF question -> Document Agent; "Explain this lecture in Tamil and generate MCQs" -> Meeting Intelligence + Education Agents).
3. Creates an `AgentExecution` record and per-agent `AgentTask` records with start/end timestamps, status, latency, and token usage.
4. Enforces backend policy gates before invoking any mutating or external tool.
5. Synthesizes a transparent response showing:
   - Answer content (supporting English, Tamil, or bilingual Tamil+English)
   - Agents invoked & execution trace
   - Source citations / page/slide/timestamp references
   - Pending approval card (if an action requires confirmation)

### Specialist Agents (11 + 2 Core Interactive Modules)
1. **Research Agent** — Queries Wikipedia/DuckDuckGo free endpoints, filters & extracts claims, attaches URLs + retrieval timestamps, treats web text as untrusted data.
2. **Document Analysis Agent** — Parses PDF/DOCX/PPTX/XLSX/TXT, chunks with page/slide/sheet metadata, runs RAG retrieval, answers strictly from evidence.
3. **Presentation Agent** — Explains slides step-by-step, builds outlines, speaker notes, viva questions, and exports `.pptx` decks.
4. **Education Agent** — Builds beginner/exam study notes, definitions, formulas, MCQs, short/long questions, and Tamil/English explanations.
5. **Business Assistant Agent** — Summarizes authorized org projects, tasks, overdue items, and meeting outcomes into executive briefings.
6. **Project Management Agent** — Creates/updates projects and tasks (subject to permission/approval), detects overdue deadlines.
7. **Finance Agent** — Deterministic Python calculation of totals, monthly burn, net cash flow, and runway; LLM only explains verified numbers.
8. **Memory Agent** — Stores/retrieves user-approved persistent preferences & facts with explicit delete/view controls.
9. **Automation Agent** — Proposes structured actions (`create_task`, `send_email_draft`, `delete_item`, etc.) into the `approvals` queue; never executes sensitive operations without backend re-verification and user approval.
10. **Communication Agent** — Drafts professional emails, agendas, and summaries for review before sending.
11. **Meeting, Seminar & Lecture Intelligence Agent (ZENO Listen & Explain)** — Coordinates audio/video ingestion, transcription (EN / TA / TA-EN), uncertain-segment marking, structured meeting summaries, simple explanations (simple English / Tamil / bilingual / beginner / with examples / technical terms / topic-by-topic), study notes, meeting intelligence, transcript-grounded Q&A with timestamps, and DOCX/PDF/TXT export.

---

## 5. Security & Data Isolation Design

- **Password Security:** Argon2id / PBKDF2-SHA256 via `passlib`/`argon2-cffi` (zero plaintext storage).
- **Session Security:** Short-lived JWT Access Tokens + Refresh Tokens; role & ownership verified on every endpoint.
- **Tenant & User Isolation:** Every personal record (`conversations`, `documents`, `recordings`, `memories`, `tasks`) checks `user_id == current_user.id`. Organization records (`projects`, `expenses`, `org_tasks`) verify active `Membership` and role hierarchy.
- **Prompt Injection Defense:** Retrieved web pages, document chunks, and transcripts are wrapped as untrusted evidence blocks; tool execution permissions are enforced exclusively in Python backend services, never by trusting LLM text.
- **Privacy & Recording Consent:** Live recording requires explicit button click, shows an active recording indicator, and displays a participant-consent notice before starting.
