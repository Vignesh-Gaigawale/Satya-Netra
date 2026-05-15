def test_register_login_and_analyze(client):
    register = client.post(
        "/register",
        json={"email": "viewer@satyanetra.test", "password": "password123", "name": "Viewer", "role": "viewer"},
    )
    assert register.status_code == 201

    login = client.post("/login", json={"email": "viewer@satyanetra.test", "password": "password123"})
    assert login.status_code == 200
    assert "access_token" in login.get_json()

    analyze = client.post("/analyze/post", json={"text": "Breaking! यह खबर तुरंत शेयर करो #ElectionWatch", "author_id": "u1"})
    payload = analyze.get_json()
    assert analyze.status_code == 200
    assert payload["riskScore"] > 0
    assert payload["language"] in {"hi", "mr"}


def test_fetch_twitter_demo_requires_role_and_stores_posts(client, analyst_token):
    blocked = client.post("/fetch/twitter", json={"limit": 3})
    assert blocked.status_code == 401

    response = client.post("/fetch/twitter", headers={"Authorization": f"Bearer {analyst_token}"}, json={"limit": 3})
    assert response.status_code == 200
    assert response.get_json()["stored"] == 3

    overview = client.get("/dashboard/overview")
    assert overview.get_json()["totalPosts"] == 3


def test_network_campaign_detection(client, analyst_token):
    client.post("/fetch/twitter", headers={"Authorization": f"Bearer {analyst_token}"}, json={"limit": 10})
    response = client.post("/analyze/network", headers={"Authorization": f"Bearer {analyst_token}"})
    assert response.status_code == 200
    assert "campaigns" in response.get_json()


def test_demo_seed_populates_exam_dashboard(client):
    response = client.post("/demo/seed")
    assert response.status_code == 200
    assert response.get_json()["totalPosts"] >= 12

    overview = client.get("/dashboard/overview").get_json()
    assert overview["totalPosts"] >= 12
    assert overview["activeAlerts"] >= 5
    assert overview["campaigns"]
