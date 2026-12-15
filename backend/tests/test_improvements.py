import json

from tests.conftest import register_and_login


def test_logout_revokes_refresh_token(client):
    r = client.post(
        "/api/auth/register",
        json={"name": "Logout Tester", "email": "logout@example.com", "password": "Password123!"},
    )
    assert r.status_code == 201
    tokens = r.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    # Refresh works before logout
    ok = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert ok.status_code == 200

    # Logout revokes refresh token
    out = client.post("/api/auth/logout", json={"refresh_token": tokens["refresh_token"]}, headers=headers)
    assert out.status_code == 200

    # Revoked refresh token is rejected
    denied = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert denied.status_code == 401


def test_magic_byte_validation_blocks_spoofed_pdf(client):
    headers = register_and_login(client, "Sec User", "sec@example.com")
    fake_pdf = b"not a real pdf binary header"
    res = client.post(
        "/api/documents",
        files={"file": ("spoofed.pdf", fake_pdf, "application/pdf")},
        headers=headers,
    )
    assert res.status_code == 400
    assert "signature" in res.json()["detail"].lower()


def test_tamil_pdf_export_and_bilingual_routing(client):
    headers = register_and_login(client, "Tamil User", "tamil@example.com")

    # 1. Tamil Listen & Explain recording + Tamil PDF export
    rec = client.post(
        "/api/listen/recordings/live",
        json={
            "title": "இயக்க முறைமை (OS Lecture)",
            "category": "lecture",
            "language_mode": "ta-en",
            "duration_seconds": 60.0,
            "consent_confirmed": True,
            "transcript_text": "Operating System என்பது CPU மற்றும் memory-யை நிர்வகிக்கும் மென்பொருள்.",
        },
        headers=headers,
    )
    assert rec.status_code == 201
    rec_id = rec.json()["id"]

    exp = client.post(
        f"/api/listen/recordings/{rec_id}/export",
        json={"doc_kind": "classroom_lecture_notes", "format": "pdf"},
        headers=headers,
    )
    assert exp.status_code == 200
    dl = client.get(exp.json()["download_url"], headers=headers)
    assert dl.status_code == 200
    assert dl.content[:5] == b"%PDF-"

    # 2. SSE streaming endpoint with Tamil finance prompt
    conv = client.post("/api/conversations", json={"title": "Tamil Stream"}, headers=headers).json()
    stream_resp = client.post(
        f"/api/conversations/{conv['id']}/messages/stream",
        json={"content": "என் செலவு மற்றும் பண நிலவரம் கணக்கிடு", "language": "ta-en"},
        headers=headers,
    )
    assert stream_resp.status_code == 200
    events = [
        json.loads(line[6:])
        for line in stream_resp.text.splitlines()
        if line.startswith("data: ")
    ]
    complete = [e for e in events if e.get("type") == "complete"]
    assert len(complete) == 1
    assert "finance_agent" in complete[0]["selected_agents"]


def test_mca_evaluation_benchmark(client):
    headers = register_and_login(client, "Eval User", "eval@example.com")
    res = client.post("/api/eval/run", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_cases"] == 25
    assert data["zeno_multi_agent"]["routing_accuracy"] >= 90.0

    runs = client.get("/api/eval/runs", headers=headers)
    assert runs.status_code == 200
    assert len(runs.json()) >= 2
