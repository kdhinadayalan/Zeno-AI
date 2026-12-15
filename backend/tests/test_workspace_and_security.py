from tests.conftest import register_and_login


def test_tasks_finance_and_approval_workflow(client):
    headers = register_and_login(client, "Biz Manager", "bizmgr@example.com")

    # 1. Create tasks
    t1 = client.post("/api/tasks", json={"title": "Prepare Viva Slides", "status": "done", "priority": "high"}, headers=headers)
    t2 = client.post("/api/tasks", json={"title": "Finish Documentation", "status": "todo", "priority": "medium"}, headers=headers)
    assert t1.status_code == 201 and t2.status_code == 201

    # 2. Add finance records (deterministic verification)
    client.post("/api/finance/records", json={"record_type": "cash_balance", "category": "Bank", "amount": 100000}, headers=headers)
    client.post("/api/finance/records", json={"record_type": "income", "category": "Retainer", "amount": 25000}, headers=headers)
    client.post("/api/finance/records", json={"record_type": "expense", "category": "Cloud", "amount": 45000}, headers=headers)

    dash = client.get("/api/business/dashboard", headers=headers)
    assert dash.status_code == 200
    d = dash.json()
    assert d["total_tasks"] == 2
    assert d["completed_tasks"] == 1
    assert d["task_completion_rate"] == 50.0
    assert d["finance"]["total_income"] == 25000.0
    assert d["finance"]["total_expense"] == 45000.0
    assert d["finance"]["net_cash_movement"] == -20000.0
    assert d["finance"]["runway_months"] == 5.0

    # 3. Automation proposal creates pending approval; NOT executed until approved
    conv = client.post("/api/conversations", json={"title": "Auto"}, headers=headers).json()
    msg = client.post(
        f"/api/conversations/{conv['id']}/messages",
        json={"content": "Create task to submit MCA final report", "language": "en"},
        headers=headers,
    )
    assert msg.status_code == 200
    app_id = msg.json()["approval_id"]
    assert app_id is not None

    # Before approval: still 2 tasks
    assert len(client.get("/api/tasks", headers=headers).json()) == 2

    # Approve -> task created
    dec = client.post(f"/api/approvals/{app_id}/decision", json={"decision": "approve"}, headers=headers)
    assert dec.status_code == 200
    assert dec.json()["status"] == "executed"
    assert len(client.get("/api/tasks", headers=headers).json()) == 3
