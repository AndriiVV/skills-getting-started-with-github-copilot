from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


@pytest.fixture
def client(monkeypatch):
    activities = {
        "Robotics Club": {
            "description": "Build and program robots",
            "schedule": "Wednesdays, 3:30 PM",
            "max_participants": 10,
            "participants": [
                "existing@mergington.edu",
                "other@mergington.edu",
            ],
        }
    }
    monkeypatch.setattr(app_module, "activities", activities)
    return TestClient(app_module.app)


def test_root_redirects_to_activity_page(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_current_activity_data(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json()["Robotics Club"]["participants"] == [
        "existing@mergington.edu",
        "other@mergington.edu",
    ]


def test_signup_adds_participant(client):
    activity_name = quote("Robotics Club", safe="")
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": "new@mergington.edu"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Signed up new@mergington.edu for Robotics Club"
    }
    assert "new@mergington.edu" in client.get("/activities").json()["Robotics Club"][
        "participants"
    ]


def test_signup_rejects_duplicate_participant(client):
    activity_name = quote("Robotics Club", safe="")
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": "existing@mergington.edu"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_signup_rejects_unknown_activity(client):
    response = client.post(
        "/activities/UnknownClub/signup",
        params={"email": "new@mergington.edu"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client):
    activity_name = quote("Robotics Club", safe="")
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": "existing@mergington.edu"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered existing@mergington.edu from Robotics Club"
    }
    assert client.get("/activities").json()["Robotics Club"]["participants"] == [
        "other@mergington.edu"
    ]


def test_unregister_rejects_unknown_activity(client):
    response = client.delete(
        "/activities/UnknownClub/signup",
        params={"email": "existing@mergington.edu"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_rejects_unregistered_participant(client):
    activity_name = quote("Robotics Club", safe="")
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": "missing@mergington.edu"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
