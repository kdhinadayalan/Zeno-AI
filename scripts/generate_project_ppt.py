"""Generate the 14-slide ZENO AI MCA & Business Presentation (.pptx)."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
AVATAR_PATH = ROOT / "web-app" / "public" / "zeno-avatar.jpg"
OUT_PATH = ROOT / "docs" / "reports" / "ZENO_AI_Project_Presentation.pptx"

# Brand Palette (Dark Navy + Electric Cyan)
BG_NAVY = RGBColor(11, 18, 32)       # #0B1220
CARD_NAVY = RGBColor(15, 23, 42)     # #0F172A
CARD_BORDER = RGBColor(6, 182, 212)  # #06B6D4
CYAN = RGBColor(34, 211, 238)        # #22D3EE
BLUE = RGBColor(37, 99, 235)         # #2563EB
EMERALD = RGBColor(16, 185, 129)     # #10B981
AMBER = RGBColor(245, 158, 11)       # #F59E0B
WHITE = RGBColor(248, 250, 252)      # #F8FAFC
MUTED = RGBColor(148, 163, 184)      # #94A3B8


def set_slide_bg(slide, color=BG_NAVY):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str, page_num: int):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = CARD_BORDER
    bar.line.fill.background()

    # Title
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.28), Inches(10.8), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = WHITE

    # Subtitle
    stb = slide.shapes.add_textbox(Inches(0.6), Inches(0.82), Inches(11.0), Inches(0.35))
    stf = stb.text_frame
    sp = stf.paragraphs[0]
    sp.text = subtitle
    sp.font.size = Pt(13)
    sp.font.color.rgb = CYAN

    # Footer
    ftb = slide.shapes.add_textbox(Inches(0.6), Inches(7.05), Inches(10.5), Inches(0.3))
    fp = ftb.text_frame.paragraphs[0]
    fp.text = "ZENO AI  |  Think · Plan · Execute  |  MCA Final-Year Project"
    fp.font.size = Pt(10)
    fp.font.color.rgb = MUTED

    ptb = slide.shapes.add_textbox(Inches(11.8), Inches(7.05), Inches(0.95), Inches(0.3))
    pp = ptb.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    pp.text = f"{page_num} / 14"
    pp.font.size = Pt(10)
    pp.font.bold = True
    pp.font.color.rgb = CYAN


def add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    heading: str,
    bullets: list[str],
    *,
    accent=CYAN,
    title_size=15,
    body_size=12,
):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_NAVY
    card.line.color.rgb = accent
    card.line.width = Pt(1.1)

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.16), Inches(width - 0.44), Inches(height - 0.3))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = heading
    p0.font.size = Pt(title_size)
    p0.font.bold = True
    p0.font.color.rgb = accent
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"•  {b}"
        p.font.size = Pt(body_size)
        p.font.color.rgb = WHITE
        p.space_after = Pt(5)


def set_notes(slide, notes: str):
    slide.notes_slide.notes_text_frame.text = notes


def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: TITLE SLIDE
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1)

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.9), Inches(3.8), Inches(0.42))
    badge.adjustments[0] = 0.5
    badge.fill.solid()
    badge.fill.fore_color.rgb = CARD_NAVY
    badge.line.color.rgb = CYAN
    btf = badge.text_frame
    bp = btf.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    bp.text = "MCA FINAL-YEAR PROJECT PRESENTATION"
    bp.font.size = Pt(11)
    bp.font.bold = True
    bp.font.color.rgb = CYAN

    t1 = s1.shapes.add_textbox(Inches(0.8), Inches(1.55), Inches(7.6), Inches(1.1))
    p = t1.text_frame.paragraphs[0]
    p.text = "ZENO AI"
    p.font.size = Pt(54)
    p.font.bold = True
    p.font.color.rgb = WHITE

    sub = s1.shapes.add_textbox(Inches(0.8), Inches(2.65), Inches(7.7), Inches(1.3))
    stf = sub.text_frame
    stf.word_wrap = True
    sp = stf.paragraphs[0]
    sp.text = "An Intelligent Personal and Business Executive Assistant Using a Collaborative Multi-Agent Architecture"
    sp.font.size = Pt(22)
    sp.font.color.rgb = CYAN

    meta = s1.shapes.add_textbox(Inches(0.8), Inches(4.35), Inches(7.5), Inches(1.9))
    mtf = meta.text_frame
    mtf.word_wrap = True
    for line in [
        "Platforms: Responsive Web App (React + TS)  &  Android App (Kotlin + Compose)",
        "Backend: Python FastAPI  |  Database: PostgreSQL + pgvector / SQLite",
        "Languages: English, Tamil & Tamil-English Bilingual (Voice + Text)",
        "Project Lead: Dhinadayalan K   |   Motto: Think · Plan · Execute",
    ]:
        mp = mtf.add_paragraph() if mtf.paragraphs[0].text else mtf.paragraphs[0]
        mp.text = line
        mp.font.size = Pt(13)
        mp.font.color.rgb = MUTED
        mp.space_after = Pt(6)

    if AVATAR_PATH.exists():
        s1.shapes.add_picture(str(AVATAR_PATH), Inches(8.75), Inches(1.15), width=Inches(3.9))

    set_notes(s1, "Welcome the panel. Introduce ZENO AI as a unified bilingual executive assistant built on a collaborative multi-agent architecture across Web and Android.")

    # SLIDE 2: AGENDA & VISION
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2)
    add_header(s2, "Project Vision & Presentation Agenda", "A practical, JARVIS-inspired executive assistant built for real workflows", 2)
    add_card(
        s2, 0.6, 1.4, 5.9, 5.3,
        "Core Vision",
        [
            "Unify personal, academic, and business operations into one coordinated AI workspace.",
            "Communicate naturally via text and Female Neural Voice in English and Tamil.",
            "Replace single-prompt guessing with selective specialist agents and verifiable sources.",
            "Enforce deterministic math for finance and Human-in-the-Loop approvals for actions.",
            "Run at ₹0 core cost on standard hardware (i5, 8 GB RAM, Windows 10) via Ollama & free tiers.",
        ],
    )
    add_card(
        s2, 6.8, 1.4, 5.9, 5.3,
        "Agenda",
        [
            "1. Problem Statement & Academic Research Gaps",
            "2. System & Collaborative 11-Agent Architecture",
            "3. ZENO Listen & Explain (Meeting & Lecture Intelligence)",
            "4. Document RAG, Business, HR & Deterministic Finance",
            "5. Female Voice Integration, Budget & Privacy Controls",
            "6. Verification, 18/18 Tests & Live Demo Plan",
        ],
        accent=EMERALD,
    )
    set_notes(s2, "Highlight the balance between academic rigor, real full-stack execution, and zero-budget practicality.")

    # SLIDE 3: PROBLEM STATEMENT & GAPS
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3)
    add_header(s3, "Problem Statement & Existing Limitations", "Why standalone chatbots fall short for executives, teams, and students", 3)
    add_card(
        s3, 0.6, 1.4, 5.9, 2.5,
        "Workflow Fragmentation",
        [
            "Users jump between separate tools for chat, PDFs, audio recording, slides, tasks, and spreadsheets.",
            "Context is lost across mobile and desktop environments.",
        ],
        accent=AMBER,
    )
    add_card(
        s3, 6.8, 1.4, 5.9, 2.5,
        "Monolithic Chatbot Weaknesses",
        [
            "Single-prompt LLMs hallucinate citations, miscalculate budgets, and mix unrelated instructions.",
            "Invoking every tool on every prompt wastes tokens and increases latency.",
        ],
        accent=AMBER,
    )
    add_card(
        s3, 0.6, 4.15, 5.9, 2.55,
        "Regional Language & Accessibility Gap",
        [
            "Weak Tamil and Tamil-English (code-mixed) explanation, voice readback, and Unicode PDF support.",
            "Busy founders need spoken 60-second executive briefings rather than raw dashboards.",
        ],
    )
    add_card(
        s3, 6.8, 4.15, 5.9, 2.55,
        "Trust, Privacy & Cost Risks",
        [
            "Sensitive business records should not blindly leak to external free-tier APIs.",
            "AI must never execute emails, tasks, or data changes without permission checks.",
        ],
        accent=EMERALD,
    )
    set_notes(s3, "Explain clearly how ZENO AI solves fragmentation, hallucination, Tamil support, and unsafe automation.")

    # SLIDE 4: OBJECTIVES & TARGET USERS
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4)
    add_header(s4, "Aim, Objectives & Target Users", "Designed for business teams, executives, educators, and students", 4)
    add_card(
        s4, 0.6, 1.4, 6.0, 5.3,
        "Primary Objectives",
        [
            "Synchronized Web (React) and Android (Jetpack Compose) clients sharing one FastAPI backend.",
            "Central Manager Agent routing selectively to 11 specialized agents with live SSE progress.",
            "ZENO Listen & Explain: consent-based recording, summaries, 7 simple modes, study notes & exports.",
            "Hybrid BM25 + Vector RRF Document RAG with page, slide, and sheet citations.",
            "Deterministic Python financial metrics, HR tracking, Excel import & Approval Gates.",
        ],
    )
    add_card(
        s4, 6.9, 1.4, 5.8, 5.3,
        "Target Users & Value",
        [
            "Founders & Managers: 60s spoken CEO briefing, cash runway, KPI rings, client proposals.",
            "Employees & HR Teams: Kanban task assignment, onboarding/leave/review tracking, RBAC.",
            "Students & Researchers: Bilingual Tamil/English lecture notes, MCQs, cited web research.",
            "Teachers & Presenters: Slide-by-slide explanations, speaker notes, downloadable .PPTX decks.",
        ],
        accent=EMERALD,
    )
    set_notes(s4, "Show how both business executives and academic users benefit from the shared multi-agent foundation.")

    # SLIDE 5: SYSTEM ARCHITECTURE
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5)
    add_header(s5, "System Architecture (Modular Monolith)", "Single backend source of truth connecting Web and Android", 5)
    add_card(
        s5, 0.6, 1.4, 3.85, 5.3,
        "1. Client Layer",
        [
            "Web: React 19 + TypeScript + Tailwind CSS + Vite (JARVIS HUD & 10 pages).",
            "Android: Kotlin + Jetpack Compose + Material 3 + OkHttp.",
            "Voice: Web Speech API, Android SpeechRecognizer & Female TTS.",
            "Zero API keys in frontend or APK.",
        ],
    )
    add_card(
        s5, 4.75, 1.4, 3.85, 5.3,
        "2. API & Orchestration",
        [
            "FastAPI REST + SSE streaming endpoints.",
            "Argon2 + JWT Auth, Refresh Revocation & 5-Role Org RBAC.",
            "Central Manager Agent + Policy & Approval Gate.",
            "Provider-Independent AI Adapter (Ollama / Gemini / Groq / Offline).",
        ],
        accent=EMERALD,
    )
    add_card(
        s5, 8.9, 1.4, 3.85, 5.3,
        "3. Tools & Data Layer",
        [
            "Parsers: PyMuPDF, python-docx, python-pptx, openpyxl.",
            "Exporters: ReportLab Unicode Tamil PDF, DOCX, PPTX, TXT.",
            "Media: imageio-ffmpeg + Edge-TTS / Cloud TTS.",
            "DB: PostgreSQL + pgvector / SQLite Dev (27 UUID tables).",
        ],
        accent=AMBER,
    )
    set_notes(s5, "Emphasize clean separation: clients never hold LLM API keys; all permissions and tools are enforced on FastAPI.")

    # SLIDE 6: MULTI-AGENT ARCHITECTURE
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6)
    add_header(s6, "Collaborative Multi-Agent Architecture", "Central Manager Agent dispatches only required specialists", 6)
    add_card(
        s6, 0.6, 1.35, 12.1, 1.45,
        "Central Manager / Orchestrator Agent (Bilingual EN + Tamil Router + SSE Stream)",
        [
            "Classifies intent across English & Tamil -> selects minimal required agents (0 for simple chat, 1–3 for multi-step tasks) -> logs AgentExecution & AgentTask traces.",
        ],
    )
    add_card(
        s6, 0.6, 3.0, 3.85, 3.7,
        "Knowledge & Content Agents",
        [
            "Research Agent (Wikipedia + DuckDuckGo cited synthesis)",
            "Document Agent (Hybrid RRF RAG with page/slide citations)",
            "Presentation Agent (Outlines, speaker notes & .PPTX export)",
            "Education Agent (Study packs, definitions & viva Q&A)",
        ],
        accent=EMERALD,
    )
    add_card(
        s6, 4.75, 3.0, 3.85, 3.7,
        "Business & Operations Agents",
        [
            "Business & HR Agent (Org briefings, onboarding, leave, reviews)",
            "Project Agent (Kanban tasks, deadlines, overdue alerts)",
            "Finance Agent (100% deterministic Python cash & runway math)",
        ],
        accent=AMBER,
    )
    add_card(
        s6, 8.9, 3.0, 3.85, 3.7,
        "Control & Intelligence Agents",
        [
            "Meeting Agent (ZENO Listen & Explain coordination)",
            "Memory Agent (User-controlled profile & preferences)",
            "Communication Agent (Professional email & agenda drafts)",
            "Automation Agent (Proposes actions into Approval Queue)",
        ],
    )
    set_notes(s6, "Explain why selective routing beats invoking all 11 agents on every prompt: lower latency, lower token usage, fewer conflicting outputs.")

    # SLIDE 7: ZENO LISTEN & EXPLAIN
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7)
    add_header(s7, "ZENO Listen & Explain (Meeting & Lecture Assistant)", "From spoken meetings, seminars, and lectures to actionable documents", 7)
    add_card(
        s7, 0.6, 1.4, 5.9, 2.55,
        "Transparent Capture & Transcription",
        [
            "Explicit Start button + mandatory participant consent confirmation (no covert recording).",
            "Live mic, audio upload & video upload (imageio-ffmpeg 16 kHz WAV extraction).",
            "Timestamped, speaker-labeled, searchable & editable transcript with [Uncertain] markers.",
        ],
    )
    add_card(
        s7, 6.8, 1.4, 5.9, 2.55,
        "7 Simple Explanation Modes",
        [
            "1. Simple English   2. Tamil (தமிழ்)   3. Tamil + English Bilingual",
            "4. Beginner Friendly   5. With Examples   6. Technical Terms   7. Topic by Topic",
            "Supports English, Tamil, and code-mixed speech explanations.",
        ],
        accent=EMERALD,
    )
    add_card(
        s7, 0.6, 4.15, 5.9, 2.55,
        "Meeting Intelligence & Study Notes",
        [
            "13-part summary: topic, overview, discussions, decisions, Q&A, action items, deadlines.",
            "Automatic Study Notes: definitions, formulas, exam key points, short/long Q&A, MCQs.",
            "Ask ZENO Q&A with clickable [MM:SS] audio timestamp scrubbing.",
        ],
        accent=AMBER,
    )
    add_card(
        s7, 6.8, 4.15, 5.9, 2.55,
        "Exports & Business Follow-Up",
        [
            "Export templates: Minutes, Lecture Notes, Executive Client Proposal, Follow-Up Email.",
            "Formats: Word (.DOCX), Unicode Tamil-ready (.PDF via NotoSansTamil), Plain Text (.TXT).",
            "One-click conversion of action items to Tasks & Follow-Up Email to Approvals.",
        ],
    )
    set_notes(s7, "Walk through the 9-tab Listen & Explain workflow, emphasizing participant consent and Tamil Unicode PDF export.")

    # SLIDE 8: DOCUMENT INTELLIGENCE & RAG
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8)
    add_header(s8, "Document Intelligence & Hybrid RRF RAG", "Evidence-grounded answers with page, slide, and sheet references", 8)
    add_card(
        s8, 0.6, 1.4, 5.9, 5.3,
        "Ingestion & Security Pipeline",
        [
            "Supported formats: PDF (PyMuPDF), DOCX, PPTX, XLSX/XLSM, TXT/MD/CSV.",
            "Magic-byte header verification rejects disguised/spoofed uploads before storage.",
            "Extracts structural metadata: PDF page_no, PPTX slide_no + notes, XLSX sheet_name.",
            "Explicitly flags image-only/scanned PDF pages requiring OCR.",
            "Private per-user storage directories & strict owner_user_id query filtering.",
        ],
    )
    add_card(
        s8, 6.8, 1.4, 5.9, 5.3,
        "Hybrid Retrieval & Prompt Safety",
        [
            "Combines BM25 lexical ranking + vector cosine similarity via Reciprocal Rank Fusion (RRF).",
            "Supports 100% offline deterministic vectors, local ONNX fastembed (bge-small), or Gemini embeddings.",
            "Wraps retrieved passages inside <untrusted_evidence> delimiters to block prompt injection.",
            "Discloses 'Not found in the uploaded document' when evidence is insufficient.",
        ],
        accent=EMERALD,
    )
    set_notes(s8, "Highlight magic-byte validation, hybrid BM25 + vector RRF retrieval, and untrusted evidence sandboxing.")

    # SLIDE 9: BUSINESS, HR, FINANCE & FEMALE VOICE
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9)
    add_header(s9, "Executive Business Suite & Female Voice Integration", "Built for founders, managers, HR teams, and daily business decisions", 9)
    add_card(
        s9, 0.6, 1.4, 5.9, 2.55,
        "60-Second Spoken Female CEO Briefing",
        [
            "Synthesizes overdue tasks, cash runway, HR records & pending approvals on one tap.",
            "Female Neural TTS: free Edge-TTS (en-IN-NeerjaNeural / ta-IN-PallaviNeural) + optional Google Cloud Chirp 3 HD Aoede.",
        ],
    )
    add_card(
        s9, 6.8, 1.4, 5.9, 2.55,
        "Deterministic Financial Engine",
        [
            "Python computes total income, expense, net cash, monthly burn & runway (no LLM guessing).",
            "Supports direct .XLSX and .CSV ledger spreadsheet imports via openpyxl.",
        ],
        accent=EMERALD,
    )
    add_card(
        s9, 0.6, 4.15, 5.9, 2.55,
        "HR, Projects & Team Operations",
        [
            "Kanban task board with priorities, due dates, and team assignees.",
            "HR tracker for onboarding, leave, attendance, and performance reviews.",
        ],
        accent=AMBER,
    )
    add_card(
        s9, 6.8, 4.15, 5.9, 2.55,
        "Confidential Mode & Budget Guardrails",
        [
            "Business Confidential Mode forces local Ollama / offline execution for private data.",
            "Monthly AI token & TTS character caps with 80% warning alerts and auto-fallback.",
        ],
    )
    set_notes(s9, "Business users care deeply about financial accuracy, data privacy, and saving time via spoken briefings and Excel import.")

    # SLIDE 10: SECURITY & PRIVACY
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10)
    add_header(s10, "Security, Privacy & Human-in-the-Loop Controls", "Defense-in-depth across authentication, files, prompts, and automation", 10)
    add_card(
        s10, 0.6, 1.4, 5.9, 5.3,
        "Authentication, Isolation & File Safety",
        [
            "Argon2id password hashing + HS256 JWT access/refresh tokens.",
            "Refresh token JTI revocation table (POST /api/auth/logout invalidates sessions).",
            "5-tier Organization RBAC: OWNER, ADMIN, MANAGER, EMPLOYEE, VIEWER.",
            "Strict tenant/user isolation verified by cross-user 403/404 integration tests.",
            "Per-IP sliding-window rate limiter, security headers & magic-byte upload checks.",
        ],
    )
    add_card(
        s10, 6.8, 1.4, 5.9, 5.3,
        "Approval Gate & Audit Accountability",
        [
            "AI models never mutate sensitive records or send external emails autonomously.",
            "Automation Agent creates structured pending rows in the approvals table.",
            "Backend re-validates user ownership and allowlists only upon explicit user approval.",
            "Every login, upload, export, settings update & approval decision writes to audit_logs.",
        ],
        accent=EMERALD,
    )
    set_notes(s10, "Explain the complete Human-in-the-Loop Approval sequence and how prompt injection cannot bypass backend permissions.")

    # SLIDE 11: ZERO-BUDGET TECH STACK & AI MODELS
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11)
    add_header(s11, "Cost-Conscious Technology & Model Strategy", "Achievable on Intel Core i5, 8 GB RAM, Windows 10 at ₹0 core cost", 11)
    add_card(
        s11, 0.6, 1.4, 5.9, 5.3,
        "Currently Active Offline & Free Stack (₹0)",
        [
            "Local LLM: Ollama gemma3:1b (~883 MB RAM on CPU, 100% offline & private).",
            "Deterministic Fallback: zeno-deterministic-v1 when Ollama or keys are absent.",
            "RAG Embeddings: BM25 + 128-dim local hash (optional fastembed BAAI/bge-small-en-v1.5).",
            "Female Voice TTS: Edge-TTS (en-IN-NeerjaNeural / ta-IN-PallaviNeural) + device TTS.",
            "Live STT: Browser Web Speech API & Android SpeechRecognizer.",
        ],
        accent=EMERALD,
    )
    add_card(
        s11, 6.8, 1.4, 5.9, 5.3,
        "Optional Cloud Adapters (.env Configurable)",
        [
            "Google AI Studio: Gemini Flash / Flash-Lite (free tier w/ strict RPM/RPD caps).",
            "Groq Cloud: Llama 3.3 & Whisper large-v3-turbo (10 RPM / 2 hr/day free tier).",
            "Google Cloud TTS: Chirp 3 HD Aoede (1M chars/mo free; $30/1M chars above).",
            "Sarvam AI: Saaras v3 Tanglish STT (free signup credits; ₹0.49/min afterward).",
            "OpenAI GPT-4o-mini: Pay-as-you-go ($0.15/1M in, $0.60/1M out).",
        ],
        accent=AMBER,
    )
    set_notes(s11, "Note that zero API keys are hardcoded anywhere in Web or Android; switching providers requires only changing backend/.env.")

    # SLIDE 12: DATABASE & CROSS-PLATFORM SYNC
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12)
    add_header(s12, "Database Schema & Cross-Platform Sync", "27 UUID-keyed relational & vector tables managed with Alembic", 12)
    add_card(
        s12, 0.6, 1.4, 5.9, 5.3,
        "Core Schema Domains (27 Tables)",
        [
            "Identity & Security: users, user_settings, organizations, memberships, revoked_tokens, audit_logs.",
            "Assistant & Agents: conversations, messages, memories, agent_executions, agent_tasks, research_sources, api_usage, eval_runs.",
            "Documents: documents, document_chunks (JSON / pgvector embeddings).",
            "Listen & Explain: recordings, transcripts, transcript_segments, meeting_summaries, action_items, generated_documents.",
            "Business & Control: projects, tasks, reminders, finance_records, hr_records, approvals.",
        ],
    )
    add_card(
        s12, 6.8, 1.4, 5.9, 5.3,
        "Web & Android Synchronization",
        [
            "Same account credentials, JWT tokens, conversations, documents & tasks across devices.",
            "Web App: 10 responsive pages + JARVIS HUD Home + SSE live agent progress.",
            "Android App: Jetpack Compose Material 3, MediaRecorder, SpeechRecognizer, TextToSpeech, Research, Slides & Agent Monitor.",
            "Alembic migrations cleanly support both SQLite dev and PostgreSQL + pgvector Docker.",
        ],
        accent=EMERALD,
    )
    set_notes(s12, "Demonstrate that Web and Android are not separate prototypes—they share the exact same database and REST/SSE APIs.")

    # SLIDE 13: TESTING & EVALUATION RESULTS
    s13 = prs.slides.add_slide(blank)
    set_slide_bg(s13)
    add_header(s13, "Testing, Verification & Academic Evaluation", "Verified automated test suite, client builds, and benchmark harness", 13)
    add_card(
        s13, 0.6, 1.4, 5.9, 5.3,
        "Observed Build & Test Results",
        [
            "Backend Integration Suite (pytest -v): 18 passed, 0 failed in 10.52s.",
            "Covers Auth/RBAC, Token Revocation, Magic-Byte Checks, Tamil PDF, Hybrid RRF RAG, PPTX Export, Listen & Explain, Excel Import, HR Ops, CEO Briefing & Approvals.",
            "Web Production Build (tsc -b && vite build): Passed (1606 modules, 5.63s, 0 TS errors).",
            "Android Debug Build (gradlew assembleDebug): BUILD SUCCESSFUL in 49s (app-debug.apk).",
        ],
        accent=EMERALD,
    )
    add_card(
        s13, 6.8, 1.4, 5.9, 5.3,
        "Academic Evaluation Strategy (/api/eval/run)",
        [
            "25-case bilingual benchmark dataset (English, Tamil, code-mixed & multi-step queries).",
            "Compares Single-Agent Baseline vs. ZENO Selective Multi-Agent on identical prompts.",
            "Measured metrics stored in eval_runs: Routing Accuracy, Task Completion Rate, Groundedness Score, Average Latency (ms), and Token Consumption.",
            "Grounds thesis claims in empirical comparison aligned with MA-RAG & MultiHop-RAG literature.",
        ],
    )
    set_notes(s13, "Report only real observed pass counts (18/18 pytest, Vite build, Gradle APK build) and explain the 25-case comparison methodology.")

    # SLIDE 14: DEMO PLAN, CONCLUSION & FUTURE SCOPE
    s14 = prs.slides.add_slide(blank)
    set_slide_bg(s14)
    add_header(s14, "Viva Demo Flow, Future Scope & Conclusion", "End-to-end live demonstration plan", 14)
    add_card(
        s14, 0.6, 1.4, 5.9, 5.3,
        "Live Demonstration Flow",
        [
            "1. Open ZENO AI Female Hologram HUD -> Play 60s Female CEO Briefing.",
            "2. Run bilingual prompt via SSE stream -> inspect Manager Agent trace & 25-case Eval table.",
            "3. Open Listen & Explain -> view 7 Simple Modes (Tamil/English), MCQs & export Unicode Tamil PDF.",
            "4. Upload PDF/Excel -> verify RAG page citations & deterministic 6.0-month runway math.",
            "5. Approve pending follow-up email in Approval Queue & verify sync on Android app.",
        ],
    )
    add_card(
        s14, 6.8, 1.4, 5.9, 5.3,
        "Conclusion & Future Enhancements",
        [
            "Delivered a working, secure, zero-cost multi-agent assistant across Web and Android.",
            "Future: Streaming duplex voice (Gemini Live API), CPU speaker diarization (sherpa-onnx), and OAuth calendar/ERP connectors.",
            "Repository: github.com/kdhinadayalan/Zeno-AI",
            "Thank You — Ready for Questions & Live Demo!",
        ],
        accent=EMERALD,
    )
    set_notes(s14, "Conclude clearly and invite panel questions.")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"Saved presentation with {len(prs.slides)} slides to {OUT_PATH}")


if __name__ == "__main__":
    build_deck()
