"""Idempotent demo & self-details seeder for ZENO AI local testing & viva demonstration."""
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import uuid

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from reportlab.pdfgen import canvas  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.database.base import SessionLocal, init_db  # noqa: E402
from app.models.entities import (  # noqa: E402
    Approval,
    Conversation,
    Document,
    DocumentChunk,
    FinanceRecord,
    HRRecord,
    Membership,
    Memory,
    Message,
    Organization,
    Project,
    Recording,
    Reminder,
    Task,
    Transcript,
    TranscriptSegment,
    User,
    UserSettings,
)
from app.services.ai.factory import run_ai_embedding  # noqa: E402
from app.services.documents.parser import chunk_sections, parse_document_file  # noqa: E402
from app.services.speech.listen_engine import analyze_transcript  # noqa: E402
from app.services.speech.transcriber import build_segments_from_text  # noqa: E402
from app.api.routes.listen import _persist_analysis  # noqa: E402


async def seed_for_user(email: str) -> None:
    init_db()
    settings = get_settings()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email.lower().strip()).first()
        if not user:
            print(f"Skipping {email}: user not found.")
            return

        # Update user display name & settings for bilingual testing
        if user.name.lower() in ("dhina", "dhinadayalan"):
            user.name = "Dhinadayalan K"
        if not user.settings:
            db.add(UserSettings(user_id=user.id, preferred_language="ta-en", theme="dark", voice_enabled=True))
        else:
            user.settings.preferred_language = "ta-en"
            user.settings.voice_enabled = True

        # 1. Self & Project Memories (only if empty)
        if db.query(Memory).filter(Memory.user_id == user.id).count() == 0:
            memories = [
                ("profile", "Name: Dhinadayalan K (Dhina), MCA Final-Year Project Lead for ZENO AI."),
                ("preference", "Preferred interaction languages: English and Tamil (Bilingual ta-en) with female voice output."),
                ("hardware", "Development system: Intel Core i5, 8 GB RAM, 512 GB SSD, Windows 10 using free/offline Ollama (gemma3:1b)."),
                ("business", "Executive focus: Tracking team tasks, client meetings, HR onboarding, and deterministic cash runway."),
            ]
            for cat, txt in memories:
                db.add(Memory(user_id=user.id, category=cat, memory_text=txt, is_approved=True))

        # 2. Organization
        if db.query(Membership).filter(Membership.user_id == user.id).count() == 0:
            org = Organization(
                name="ZENO Executive Labs",
                slug=f"zeno-labs-{uuid.uuid4().hex[:6]}",
                owner_user_id=user.id,
            )
            db.add(org)
            db.flush()
            db.add(Membership(user_id=user.id, organization_id=org.id, role="OWNER"))

        # 3. Projects & Tasks
        now = datetime.now(timezone.utc)
        if db.query(Task).filter(Task.user_id == user.id).count() == 0:
            p1 = Project(
                owner_user_id=user.id,
                name="ZENO AI MCA & Business Suite",
                description="Multi-agent executive assistant across Web & Android",
                status="active",
                deadline=now + timedelta(days=14),
            )
            db.add(p1)
            db.flush()

            sample_tasks = [
                ("Verify Female Voice 60s CEO Briefing", "done", "high", now - timedelta(days=1)),
                ("Finalize MCA Viva Presentation Slides", "done", "high", now + timedelta(days=2)),
                ("Review Q4 Client Discovery Meeting Notes", "in_progress", "high", now + timedelta(days=1)),
                ("Import Monthly Expense Sheet & Check Runway", "review", "medium", now + timedelta(days=3)),
                ("Submit Final Project Documentation & Diagrams", "todo", "urgent", now - timedelta(days=1)),  # 1 overdue for demo
            ]
            for title, st, prio, due in sample_tasks:
                t = Task(user_id=user.id, project_id=p1.id, title=title, status=st, priority=prio, due_date=due)
                db.add(t)
                db.flush()
                if st == "todo":
                    db.add(Reminder(user_id=user.id, task_id=t.id, title=f"Reminder: {title}", remind_at=now + timedelta(hours=4)))

        # 4. Finance Records (Deterministic 6.0 months runway)
        if db.query(FinanceRecord).filter(FinanceRecord.user_id == user.id).count() == 0:
            fin_entries = [
                ("cash_balance", "Operating Bank Account", 240000.0, "Starting business reserve"),
                ("income", "Client Retainer", 85000.0, "Monthly SaaS & consulting retainer"),
                ("expense", "Team & Operations", 95000.0, "Monthly engineering & admin payroll"),
                ("expense", "Infrastructure & Tools", 30000.0, "Hosting, domain & software licenses"),
            ]
            for rtype, cat, amt, desc in fin_entries:
                db.add(
                    FinanceRecord(
                        user_id=user.id,
                        record_type=rtype,
                        category=cat,
                        amount=amt,
                        currency="INR",
                        description=desc,
                        transaction_date=now,
                    )
                )

        # 5. HR & Team Operations Records
        if db.query(HRRecord).filter(HRRecord.user_id == user.id).count() == 0:
            hr_entries = [
                ("Ananya R.", "Engineering", "onboarding", "completed", "Backend FastAPI & database setup done"),
                ("Karthik M.", "Operations", "attendance", "active", "Leading client onboarding & sprint standups"),
                ("Priya S.", "Product Design", "review", "scheduled", "UI/UX & accessibility audit scheduled"),
            ]
            for name, dept, rtype, st, notes in hr_entries:
                db.add(HRRecord(user_id=user.id, employee_name=name, department=dept, record_type=rtype, status=st, notes=notes))

        # 6. Sample Indexed PDF Document
        if db.query(Document).filter(Document.owner_user_id == user.id).count() == 0:
            user_dir = settings.storage_path / "uploads" / user.id
            user_dir.mkdir(parents=True, exist_ok=True)
            pdf_path = user_dir / f"{uuid.uuid4().hex}.pdf"
            c = canvas.Canvas(str(pdf_path))
            c.drawString(60, 760, "ZENO AI - Executive Multi-Agent Assistant Brief")
            c.drawString(60, 730, "Project Lead: Dhinadayalan K (MCA Final-Year Project)")
            c.drawString(60, 700, "Architecture: React + Kotlin Compose + FastAPI + Manager Agent + 11 Specialists.")
            c.drawString(60, 670, "Document Intelligence uses hybrid BM25 + Vector Reciprocal Rank Fusion (RRF).")
            c.drawString(60, 640, "Business Finance Agent enforces deterministic Python formulas for runway and burn.")
            c.showPage()
            c.save()

            sections, pages = parse_document_file(pdf_path, "application/pdf")
            chunks = chunk_sections(sections)
            doc = Document(
                owner_user_id=user.id,
                filename="ZENO_AI_Executive_Overview.pdf",
                storage_path=str(pdf_path),
                mime_type="application/pdf",
                size_bytes=pdf_path.stat().st_size,
                status="indexed",
                page_count=pages,
                summary_text=sections[0].text[:400] if sections else "",
            )
            db.add(doc)
            db.flush()
            for idx, ch in enumerate(chunks):
                vec = await run_ai_embedding(ch.text)
                db.add(
                    DocumentChunk(
                        document_id=doc.id,
                        chunk_index=idx,
                        chunk_text=ch.text,
                        embedding_json=vec,
                        page_no=ch.page_no,
                    )
                )

        # 7. Sample Listen & Explain Recordings (1 Business Meeting + 1 Bilingual Lecture)
        if db.query(Recording).filter(Recording.user_id == user.id).count() == 0:
            samples = [
                (
                    "Q4 Client Discovery & Product Sync",
                    "meeting",
                    "en",
                    245.0,
                    "Dhina: Welcome everyone to our Q4 client discovery sync.\n"
                    "Karthik: The client requested weekly executive KPI briefings and PDF export for meeting minutes.\n"
                    "Ananya: We decided to enable Business Confidential Mode so sensitive financial data runs locally.\n"
                    "Dhina: Agreed. Karthik will send the updated client proposal by Friday.",
                ),
                (
                    "OS Lecture: CPU Scheduling & Memory (TA-EN)",
                    "lecture",
                    "ta-en",
                    180.0,
                    "Professor: Today we learn how the operating system manages CPU scheduling and memory allocation.\n"
                    "Professor: Round Robin gives every process a fixed time quantum for fair multitasking.\n"
                    "Student: What happens if the time quantum is very small?\n"
                    "Professor: Too many context switches increase CPU overhead. Revise the scheduling formulas before Friday.",
                ),
            ]
            for title, cat, lang, dur, text in samples:
                rec = Recording(
                    user_id=user.id,
                    title=title,
                    category=cat,
                    source_type="live_mic",
                    language_mode=lang,
                    duration_seconds=dur,
                    status="processed",
                    consent_confirmed=True,
                )
                db.add(rec)
                db.flush()
                tr = Transcript(
                    recording_id=rec.id,
                    full_text=text,
                    language_detected=lang,
                    provider="demo_seed",
                    word_count=len(text.split()),
                    has_uncertain_segments=False,
                )
                db.add(tr)
                db.flush()
                for s in build_segments_from_text(text, total_duration=dur):
                    db.add(
                        TranscriptSegment(
                            transcript_id=tr.id,
                            segment_index=s.segment_index,
                            start_seconds=s.start_seconds,
                            end_seconds=s.end_seconds,
                            speaker_label=s.speaker_label,
                            text=s.text,
                            confidence=s.confidence,
                            is_uncertain=s.is_uncertain,
                        )
                    )
                analysis = await analyze_transcript(
                    db=db,
                    user_id=user.id,
                    title=title,
                    category=cat,
                    transcript_text=text,
                    language_mode=lang,
                )
                _persist_analysis(db, rec, user.id, analysis)

        # 8. Sample Pending Approval & Conversation
        if db.query(Approval).filter(Approval.user_id == user.id).count() == 0:
            db.add(
                Approval(
                    user_id=user.id,
                    action_type="send_email_draft",
                    summary="Approve Follow-Up Email Draft: Q4 Client Discovery & Product Sync",
                    payload_json={
                        "title": "Q4 Client Discovery & Product Sync",
                        "draft_body": "Subject: Follow-up & Action Items — Q4 Client Discovery\n\nHi Team,\nKarthik will send the updated client proposal by Friday.\n\nRegards,\nDhinadayalan K",
                    },
                    status="pending",
                )
            )

        if db.query(Conversation).filter(Conversation.user_id == user.id).count() == 0:
            conv = Conversation(user_id=user.id, title="Executive Project Setup", mode="assistant")
            db.add(conv)
            db.flush()
            db.add(Message(conversation_id=conv.id, role="user", content="Introduce my ZENO AI project and check my readiness."))
            db.add(
                Message(
                    conversation_id=conv.id,
                    role="assistant",
                    content=(
                        "Welcome Dhinadayalan K! Your ZENO AI workspace is ready with sample tasks, "
                        "deterministic financial metrics (₹2,40,000 cash reserve, 6.0 months runway), "
                        "HR records, an indexed overview PDF, and two Listen & Explain sessions."
                    ),
                )
            )

        db.commit()
        print(f"Seeded rich testing & self details for: {email}")
    finally:
        db.close()


async def main():
    for em in ("dhina.demo@example.com", "dhina@gmail.com", "dhina1@gmail.com"):
        await seed_for_user(em)


if __name__ == "__main__":
    asyncio.run(main())
