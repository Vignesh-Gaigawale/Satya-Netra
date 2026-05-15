import pytest

from backend.app import create_app
from backend.extensions import db


@pytest.fixture()
def app():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "JWT_SECRET_KEY": "test-secret",
            "CORS_ORIGINS": "*",
            "TWITTER_BEARER_TOKEN": "",
            "INSTAGRAM_ACCESS_TOKEN": "",
            "INSTAGRAM_BUSINESS_ACCOUNT_ID": "",
        }
    )
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def analyst_token(client):
    client.post(
        "/register",
        json={"email": "analyst@satyanetra.test", "password": "password123", "name": "Analyst", "role": "analyst"},
    )
    response = client.post("/login", json={"email": "analyst@satyanetra.test", "password": "password123"})
    return response.get_json()["access_token"]
