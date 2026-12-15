import io

from docx import Document as DocxDocument
from openpyxl import Workbook

from tests.conftest import register_and_login


def test_memory_crud_and_isolation(client):
    u1 = register_and_login(client, "Mem User 1", "mem1@example.com")
    u2 = register_and_login(client, "Mem User 2", "mem2@example.com")

    created = client.post(
        "/api/memories",
        json={"category": "preference", "memory_text": "Explain technical terms in Tamil and English."},
        headers=u1,
    )
    assert created.status_code == 201
    mem_id = created.json()["id"]

    assert len(client.get("/api/memories", headers=u1).json()) == 1
    assert len(client.get("/api/memories", headers=u2).json()) == 0

    # User 2 cannot delete User 1's memory
    del_denied = client.delete(f"/api/memories/{mem_id}", headers=u2)
    assert del_denied.status_code == 404


def test_docx_and_xlsx_parsing_and_rag(client):
    u1 = register_and_login(client, "Office User", "office@example.com")

    # DOCX
    docx_buf = io.BytesIO()
    d = DocxDocument()
    d.add_paragraph("ZENO Listen & Explain supports DOCX, PDF, and TXT exports.")
    d.save(docx_buf)

    up_docx = client.post(
        "/api/documents",
        files={"file": ("report.docx", docx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=u1,
    )
    assert up_docx.status_code == 201
    assert up_docx.json()["status"] == "indexed"

    # XLSX
    wb = Workbook()
    ws = wb.active
    ws.title = "Budget"
    ws.append(["Category", "Amount"])
    ws.append(["Server", 1200])
    xlsx_buf = io.BytesIO()
    wb.save(xlsx_buf)

    up_xlsx = client.post(
        "/api/documents",
        files={"file": ("budget.xlsx", xlsx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=u1,
    )
    assert up_xlsx.status_code == 201
    assert up_xlsx.json()["status"] == "indexed"
