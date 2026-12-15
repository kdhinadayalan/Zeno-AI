from tests.conftest import register_and_login


def test_health_check(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_login_and_me(client):
    headers = register_and_login(client, "Alice Kumar", "alice@example.com")
    me = client.get("/api/me", headers=headers)
    assert me.status_code == 200
    data = me.json()
    assert data["email"] == "alice@example.com"
    assert data["settings"]["preferred_language"] == "en"

    # Invalid password rejected
    bad = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "wrong"})
    assert bad.status_code == 401


def test_settings_update_and_audit_logs(client):
    headers = register_and_login(client, "Bala Murugan", "bala@example.com")
    upd = client.patch("/api/settings", json={"preferred_language": "ta-en", "theme": "light"}, headers=headers)
    assert upd.status_code == 200
    assert upd.json()["preferred_language"] == "ta-en"

    logs = client.get("/api/audit-logs", headers=headers)
    assert logs.status_code == 200
    actions = [x["action"] for x in logs.json()]
    assert "user.register" in actions
    assert "settings.update" in actions


def test_org_rbac_isolation(client):
    owner_headers = register_and_login(client, "Owner User", "owner@example.com")
    outsider_headers = register_and_login(client, "Outsider", "outsider@example.com")
    employee_headers = register_and_login(client, "Emp User", "emp@example.com")

    org_res = client.post("/api/organizations", json={"name": "Zeno Labs"}, headers=owner_headers)
    assert org_res.status_code == 201
    org_id = org_res.json()["id"]

    # Outsider cannot list members
    denied = client.get(f"/api/organizations/{org_id}/members", headers=outsider_headers)
    assert denied.status_code == 403

    # Owner adds employee
    add_res = client.post(
        f"/api/organizations/{org_id}/members",
        json={"email": "emp@example.com", "role": "EMPLOYEE"},
        headers=owner_headers,
    )
    assert add_res.status_code == 201

    # Employee cannot add another member (requires ADMIN+)
    emp_add = client.post(
        f"/api/organizations/{org_id}/members",
        json={"email": "outsider@example.com", "role": "VIEWER"},
        headers=employee_headers,
    )
    assert emp_add.status_code == 403
