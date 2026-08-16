def test_root_health(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "running" in response.json()["message"].lower()


def test_api_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_database_health(client):
    response = client.get("/api/health/database")
    assert response.status_code in (200, 503)
    body = response.json()
    assert body["database"] == "career_predictor"
    assert body["status"] in ("connected", "disconnected")


def test_llm_health(client):
    response = client.get("/api/health/llm")
    assert response.status_code == 200
    body = response.json()
    assert "provider" in body


def test_jobs_health(client):
    response = client.get("/api/health/jobs")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
