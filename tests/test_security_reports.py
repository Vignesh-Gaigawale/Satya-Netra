from backend.models import AuditLog
from backend.extensions import db


def _register_and_login(client, email="admin@satyanetra.test", role="admin"):
    client.post("/register", json={"email": email, "password": "password123", "name": "Admin", "role": role})
    login = client.post("/login", json={"email": email, "password": "password123"})
    return login.get_json()["access_token"]


def test_password_reset_flow(client):
    client.post("/register", json={"email": "reset@satyanetra.test", "password": "password123", "name": "Reset", "role": "viewer"})
    forgot = client.post("/password/forgot", json={"email": "reset@satyanetra.test"})
    token = forgot.get_json()["resetToken"]
    reset = client.post("/password/reset", json={"token": token, "password": "newpassword123"})
    assert reset.status_code == 200

    login = client.post("/login", json={"email": "reset@satyanetra.test", "password": "newpassword123"})
    assert login.status_code == 200


def test_reports_and_audit_logs(client):
    token = _register_and_login(client)
    client.post("/analyze/post", json={"text": "Breaking! share now #Alert", "author_id": "u1"})
    report = client.get("/reports?format=csv", headers={"Authorization": f"Bearer {token}"})
    assert report.status_code == 200

    with client.application.app_context():
        assert db.session.query(AuditLog).count() > 0

    logs = client.get("/admin/audit-logs", headers={"Authorization": f"Bearer {token}"})
    assert logs.status_code == 200
    assert logs.get_json()["logs"]


def test_rate_limit_can_block(client):
    app = client.application
    app.config["RATE_LIMIT_PER_MINUTE"] = 1
    first = client.post("/password/forgot", json={"email": "missing@satyanetra.test"})
    second = client.post("/password/forgot", json={"email": "missing@satyanetra.test"})
    assert first.status_code == 200
    assert second.status_code == 429
