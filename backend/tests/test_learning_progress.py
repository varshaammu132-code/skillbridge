"""Tests for Learning Progress Tracking API endpoints."""


def test_get_and_update_learning_progress(client, auth_headers):
    headers = auth_headers(email="progress_user1@example.com")

    # 1. Generate a roadmap
    rm_resp = client.post(
        "/api/roadmaps",
        json={"role": "Frontend Developer", "missing_skills": ["React", "TypeScript"]},
        headers=headers,
    )
    assert rm_resp.status_code == 201
    roadmap_id = rm_resp.json()["id"]

    # 2. Get progress
    prog_resp = client.get(f"/api/learning-progress/{roadmap_id}", headers=headers)
    assert prog_resp.status_code == 200
    prog_data = prog_resp.json()
    assert prog_data["role"] == "Frontend Developer"
    assert "React" in prog_data["skill_statuses"]
    assert prog_data["completion_percentage"] == 0.0

    # 3. Update skill to in_progress
    upd_resp = client.put(
        f"/api/learning-progress/{roadmap_id}/skill",
        json={"skill": "React", "status": "in_progress", "notes": "Started module 1"},
        headers=headers,
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["skill_statuses"]["React"]["status"] == "in_progress"

    # 4. Update skill to completed
    upd_resp2 = client.put(
        f"/api/learning-progress/{roadmap_id}/skill",
        json={"skill": "React", "status": "completed", "notes": "Built demo project"},
        headers=headers,
    )
    assert upd_resp2.status_code == 200
    assert upd_resp2.json()["completed_count"] == 1
    assert upd_resp2.json()["completion_percentage"] > 0


def test_learning_progress_summary(client, auth_headers):
    headers = auth_headers(email="progress_user2@example.com")

    # Generate a roadmap
    rm_resp = client.post(
        "/api/roadmaps",
        json={"role": "Backend Developer", "missing_skills": ["FastAPI", "Docker"]},
        headers=headers,
    )
    roadmap_id = rm_resp.json()["id"]

    # Mark one skill completed
    client.put(
        f"/api/learning-progress/{roadmap_id}/skill",
        json={"skill": "FastAPI", "status": "completed"},
        headers=headers,
    )

    # Get summary
    sum_resp = client.get("/api/learning-progress/summary", headers=headers)
    assert sum_resp.status_code == 200
    sum_data = sum_resp.json()
    assert sum_data["total_active_roadmaps"] == 1
    assert sum_data["overall_skills_completed"] == 1
    assert sum_data["overall_completion_percentage"] > 0


def test_learning_progress_invalid_roadmap_id(client, auth_headers):
    headers = auth_headers(email="progress_user3@example.com")
    resp = client.get("/api/learning-progress/invalid-roadmap-id", headers=headers)
    assert resp.status_code == 404
