import pytest


def register(client, email, industry="Fashion"):
    return client.post("/api/v1/auth/register", json={"name": "Researcher", "email": email, "password": "correct horse battery", "industry": industry})


def test_register_login_industry_and_no_public_admin(client):
    response = register(client, "one@example.test", "Beauty")
    assert response.status_code == 201
    payload = response.json()
    assert payload["user"]["industry"] == "Beauty"
    assert payload["user"]["role"] == "user"
    assert "password_hash" not in payload["user"]
    assert client.get("/api/v1/auth/me").status_code == 401
    client.headers["Authorization"] = f"Bearer {payload['access_token']}"
    assert client.get("/api/v1/auth/me").json()["industry"] == "Beauty"
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401
    login = client.post("/api/v1/auth/login", json={"email": "one@example.test", "password": "wrong password"})
    assert login.status_code == 401
    login = client.post("/api/v1/auth/login", json={"email": "one@example.test", "password": "correct horse battery"})
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "user"


def test_keyword_duplicate_and_cross_user_access(client):
    first = register(client, "first@example.test").json()
    client.headers["Authorization"] = f"Bearer {first['access_token']}"
    keyword = client.post("/api/v1/keywords", json={"keyword": "quiet luxury"})
    assert keyword.status_code == 201
    assert client.post("/api/v1/keywords", json={"keyword": " Quiet   Luxury "}).status_code == 409
    key_id = keyword.json()["id"]
    second = register(client, "second@example.test").json()
    client.headers["Authorization"] = f"Bearer {second['access_token']}"
    assert client.delete(f"/api/v1/keywords/{key_id}").status_code == 404
    assert client.get("/api/v1/keywords").json() == []


def test_run_configuration_rejects_invalid_window(client):
    token = register(client, "runs@example.test").json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    keyword = client.post("/api/v1/keywords", json={"keyword": "glass skin"}).json()
    response = client.post("/api/v1/forecast-runs", json={"keyword_ids": [keyword["id"]], "analysis_days": 30, "test_days": 30, "horizon_days": 2})
    assert response.status_code == 422


def test_profile_and_password_settings(client):
    auth = register(client, "profile@example.test").json()
    client.headers["Authorization"] = f"Bearer {auth['access_token']}"
    keyword = client.post("/api/v1/keywords", json={"keyword": "skin tint"}).json()

    response = client.patch("/api/v1/auth/profile", json={"name": "New Name", "industry": "Beauty"})
    assert response.status_code == 200
    assert response.json()["industry"] == "Beauty"
    assert client.get("/api/v1/keywords").json()[0]["industry"] == "Beauty"

    changed = client.post("/api/v1/auth/change-password", json={
        "current_password": "correct horse battery", "new_password": "another correct password"
    })
    assert changed.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401
    login = client.post("/api/v1/auth/login", json={
        "email": "profile@example.test", "password": "another correct password"
    })
    assert login.status_code == 200
    assert keyword["value"] == "skin tint"


def test_json_report_download_is_not_supported(client):
    auth = register(client, "report@example.test").json()
    client.headers["Authorization"] = f"Bearer {auth['access_token']}"
    assert client.get("/api/v1/forecast-runs/1/reports/json").status_code == 404
