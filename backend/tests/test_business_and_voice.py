import io

from openpyxl import Workbook

from tests.conftest import register_and_login


def test_voice_speak_and_usage_budget_summary(client):
    headers = register_and_login(client, "Voice Biz", "voicebiz@example.com")

    voices = client.get("/api/voice/voices", headers=headers)
    assert voices.status_code == 200
    assert len(voices.json()["female_voices"]) == 2

    # Speak short executive greeting (returns audio/mpeg from Edge-TTS or client_tts JSON if offline)
    speak = client.post(
        "/api/voice/speak",
        json={"text": "Good morning, here is your executive briefing.", "language": "en", "rate": 1.0},
        headers=headers,
    )
    assert speak.status_code == 200
    assert speak.headers["content-type"].startswith("audio/") or speak.json()["mode"] == "client_tts"

    # Lower TTS limit & enable confidential mode
    client.patch(
        "/api/settings",
        json={"confidential_mode": True, "monthly_tts_char_limit": 1000, "alert_threshold_pct": 10},
        headers=headers,
    )
    summary = client.get("/api/usage/summary", headers=headers)
    assert summary.status_code == 200
    s = summary.json()
    assert s["confidential_mode"] is True
    assert s["tts_chars_used"] >= 10


def test_finance_excel_import_hr_and_ceo_briefing(client):
    headers = register_and_login(client, "Founder", "founder@example.com")

    # 1. Import XLSX financial ledger
    wb = Workbook()
    ws = wb.active
    ws.append(["record_type", "category", "amount", "description"])
    ws.append(["cash_balance", "Bank", 200000, "Opening cash"])
    ws.append(["income", "Client Retainer", 50000, "Invoice 101"])
    ws.append(["expense", "Payroll", 90000, "Team salaries"])
    buf = io.BytesIO()
    wb.save(buf)

    imp = client.post(
        "/api/finance/import",
        files={"file": ("ledger.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=headers,
    )
    assert imp.status_code == 200
    assert imp.json()["imported_rows"] == 3

    # 2. Add HR record
    hr = client.post(
        "/api/hr/records",
        json={"employee_name": "Priya Nair", "department": "Operations", "record_type": "onboarding", "status": "completed"},
        headers=headers,
    )
    assert hr.status_code == 201
    assert len(client.get("/api/hr/records", headers=headers).json()) == 1

    # 3. 60-second CEO executive briefing
    brief = client.get("/api/business/briefing", headers=headers)
    assert brief.status_code == 200
    b = brief.json()
    assert "executive briefing" in b["spoken_text"].lower()
    assert b["hr_records"] == 1
    assert b["finance"]["runway_months"] == 5.0


def test_meeting_to_proposal_and_followup_approval(client):
    headers = register_and_login(client, "Exec Lead", "execlead@example.com")

    rec = client.post(
        "/api/listen/recordings/live",
        json={
            "title": "Q4 Client Discovery Call",
            "category": "meeting",
            "language_mode": "en",
            "duration_seconds": 180.0,
            "consent_confirmed": True,
            "transcript_text": "Client requested a mobile portal. Karthik will send the proposal by Monday.",
        },
        headers=headers,
    )
    assert rec.status_code == 201
    rec_id = rec.json()["id"]

    # Export Executive Proposal
    prop = client.post(
        f"/api/listen/recordings/{rec_id}/export",
        json={"doc_kind": "executive_proposal", "format": "docx"},
        headers=headers,
    )
    assert prop.status_code == 200
    assert "Executive Brief" in prop.json()["content_markdown"]

    # Propose follow-up email -> creates pending Approval
    follow = client.post(f"/api/listen/recordings/{rec_id}/propose-followup", headers=headers)
    assert follow.status_code == 200
    assert follow.json()["status"] == "pending"
    assert "Subject: Follow-up" in follow.json()["draft_preview"]
