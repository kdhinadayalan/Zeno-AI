from tests.conftest import register_and_login


def test_chat_and_selective_agent_routing(client):
    headers = register_and_login(client, "Chat User", "chatuser@example.com")

    conv = client.post("/api/conversations", json={"title": "Test Session"}, headers=headers)
    assert conv.status_code == 201
    conv_id = conv.json()["id"]

    # 1. Simple greeting should not invoke specialist agents unnecessarily
    r1 = client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"content": "Hello ZENO, good morning!", "language": "en"},
        headers=headers,
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["intent"] == "general_assistant"
    assert d1["selected_agents"] == []

    # 2. Multi-agent prompt: finance + project
    r2 = client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"content": "Check my expense runway and overdue tasks in my project", "language": "en"},
        headers=headers,
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert "finance_agent" in d2["selected_agents"]
    assert "project_agent" in d2["selected_agents"]
    assert "research_agent" not in d2["selected_agents"]

    # 3. Conversation history persisted
    msgs = client.get(f"/api/conversations/{conv_id}/messages", headers=headers)
    assert msgs.status_code == 200
    assert len(msgs.json()) == 4

    # 4. Executions monitor records the trace
    execs = client.get("/api/executions", headers=headers)
    assert execs.status_code == 200
    assert len(execs.json()) >= 2
