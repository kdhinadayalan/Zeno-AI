import io

from reportlab.pdfgen import canvas

from tests.conftest import register_and_login


def _make_sample_pdf_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.showPage()
    c.save()
    return buf.getvalue()


def test_document_upload_rag_and_isolation(client):
    u1 = register_and_login(client, "Doc Owner", "docowner@example.com")
    u2 = register_and_login(client, "Other User", "otherdoc@example.com")

    pdf_bytes = _make_sample_pdf_bytes(
        "ZENO AI uses PostgreSQL with pgvector for semantic retrieval and FastAPI for REST orchestration."
    )
    up = client.post(
        "/api/documents",
        files={"file": ("zeno_notes.pdf", pdf_bytes, "application/pdf")},
        headers=u1,
    )
    assert up.status_code == 201
    doc = up.json()
    assert doc["status"] == "indexed"
    assert doc["page_count"] == 1
    doc_id = doc["id"]

    # Ask grounded question
    ask = client.post(
        f"/api/documents/{doc_id}/ask",
        json={"question": "What database does ZENO AI use?", "language": "en"},
        headers=u1,
    )
    assert ask.status_code == 200
    ans = ask.json()
    assert "PostgreSQL" in ans["answer"] or "pgvector" in ans["answer"]
    assert len(ans["citations"]) >= 1
    assert "p.1" in ans["citations"][0]["reference"]

    # Cross-user access denied
    denied = client.post(
        f"/api/documents/{doc_id}/ask",
        json={"question": "Read secret", "language": "en"},
        headers=u2,
    )
    assert denied.status_code == 404


def test_presentation_generation_and_download(client):
    headers = register_and_login(client, "Presenter", "presenter@example.com")
    gen = client.post(
        "/api/presentations/generate",
        json={"topic": "Operating Systems Process Scheduling", "slide_count": 4, "language": "en"},
        headers=headers,
    )
    assert gen.status_code == 200
    data = gen.json()
    assert len(data["slides"]) == 4

    dl = client.get(data["download_url"], headers=headers)
    assert dl.status_code == 200
    assert len(dl.content) > 1000
