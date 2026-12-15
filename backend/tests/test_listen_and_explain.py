from tests.conftest import register_and_login


def test_listen_and_explain_full_workflow(client):
    headers = register_and_login(client, "Lecture User", "lecture@example.com")

    # 1. Consent required
    no_consent = client.post(
        "/api/listen/recordings/live",
        json={
            "title": "OS Lecture 1",
            "category": "lecture",
            "language_mode": "ta-en",
            "duration_seconds": 95.0,
            "consent_confirmed": False,
            "transcript_text": "The operating system manages process scheduling and memory allocation.",
        },
        headers=headers,
    )
    assert no_consent.status_code == 400

    # 2. Save live recording with consent
    saved = client.post(
        "/api/listen/recordings/live",
        json={
            "title": "OS Lecture 1: Scheduling",
            "category": "lecture",
            "language_mode": "ta-en",
            "duration_seconds": 120.0,
            "consent_confirmed": True,
            "transcript_text": (
                "Professor: Today we discuss CPU scheduling and memory allocation.\n"
                "Professor: Round Robin scheduling gives each process a fixed time quantum.\n"
                "Student: What happens if the time quantum is too small?\n"
                "Professor: Too many context switches will increase overhead. Ravi will prepare the lab assignment by Friday."
            ),
        },
        headers=headers,
    )
    assert saved.status_code == 201
    rec_id = saved.json()["id"]

    # 3. Inspect detail: transcript, summary, 7 simple explanation modes, study notes, action items
    detail = client.get(f"/api/listen/recordings/{rec_id}", headers=headers)
    assert detail.status_code == 200
    d = detail.json()
    assert d["transcript"]["word_count"] > 20
    assert len(d["transcript"]["segments"]) == 4

    modes = d["summary"]["simple_explanations_json"]
    for key in ("simple_english", "tamil", "bilingual", "beginner", "with_examples", "technical_terms", "topic_by_topic"):
        assert key in modes and len(modes[key]) > 10

    assert "mcqs" in d["summary"]["study_notes_json"]
    assert len(d["action_items"]) >= 1

    # 4. Ask ZENO about the recording
    qa = client.post(
        f"/api/listen/recordings/{rec_id}/ask",
        json={"question": "What did the student ask about time quantum?", "language": "en"},
        headers=headers,
    )
    assert qa.status_code == 200
    assert len(qa.json()["references"]) >= 1

    # 5. Export DOCX, PDF, and TXT
    for fmt in ("docx", "pdf", "txt"):
        exp = client.post(
            f"/api/listen/recordings/{rec_id}/export",
            json={"doc_kind": "classroom_lecture_notes", "format": fmt},
            headers=headers,
        )
        assert exp.status_code == 200
        dl = client.get(exp.json()["download_url"], headers=headers)
        assert dl.status_code == 200
        assert len(dl.content) > 50

    # 6. Edit transcript manually
    upd = client.put(
        f"/api/listen/recordings/{rec_id}/transcript",
        json={"full_text": "Updated transcript: Operating systems manage CPU scheduling and paging.", "reanalyze": True},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["segments_count"] >= 1
