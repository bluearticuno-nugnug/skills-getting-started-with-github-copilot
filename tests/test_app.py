import pytest
from fastapi.testclient import TestClient

import src.app as app_module


@pytest.fixture
def api_client(monkeypatch):
    monkeypatch.setattr(
        app_module,
        "activities",
        {
            "Test Activity": {
                "description": "A test activity",
                "schedule": "Mondays",
                "max_participants": 10,
                "participants": ["existing@example.com"],
            }
        },
    )
    return TestClient(app_module.app)


def test_root_redirects_to_web_app(api_client):
    response = api_client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_data(api_client):
    response = api_client.get("/activities")

    assert response.status_code == 200
    assert response.json()["Test Activity"]["participants"] == ["existing@example.com"]
    assert response.json()["Test Activity"]["max_participants"] == 10


def test_signup_adds_participant(api_client):
    response = api_client.post(
        "/activities/Test Activity/signup",
        params={"email": "new@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Signed up new@example.com for Test Activity"}
    participants = api_client.get("/activities").json()["Test Activity"]["participants"]
    assert participants == ["existing@example.com", "new@example.com"]


def test_signup_rejects_duplicate_participant(api_client):
    response = api_client.post(
        "/activities/Test Activity/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_signup_rejects_unknown_activity(api_client):
    response = api_client.post(
        "/activities/Unknown Activity/signup",
        params={"email": "new@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(api_client):
    response = api_client.delete(
        "/activities/Test Activity/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered existing@example.com from Test Activity"
    }
    participants = api_client.get("/activities").json()["Test Activity"]["participants"]
    assert participants == []


def test_unregister_rejects_unregistered_participant(api_client):
    response = api_client.delete(
        "/activities/Test Activity/signup",
        params={"email": "missing@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_rejects_unknown_activity(api_client):
    response = api_client.delete(
        "/activities/Unknown Activity/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
