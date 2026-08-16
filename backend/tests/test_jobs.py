"""Tests for Job Search and Smart Matching Engine."""


def test_job_search(client):
    resp = client.get("/api/jobs/search?q=Data+Analyst&location=Bangalore")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_found"] > 0
    assert "jobs" in data
    assert any("title" in j for j in data["jobs"])


def test_recommended_jobs_for_user(client, auth_headers):
    headers = auth_headers(email="job_match_user@example.com")

    # Create a resume first
    res_resp = client.post(
        "/api/resumes",
        json={
            "name": "Alex",
            "email": "alex@example.com",
            "skills": ["Python", "SQL", "Pandas"],
        },
        headers=headers,
    )
    assert res_resp.status_code == 201

    # Request recommended jobs
    rec_resp = client.get("/api/jobs/recommended?role=Data+Analyst", headers=headers)
    assert rec_resp.status_code == 200
    rec_data = rec_resp.json()
    assert rec_data["total_recommended"] > 0
    top_job = rec_data["jobs"][0]
    assert "match_percentage" in top_job
    assert "matched_skills" in top_job
    assert "missing_skills" in top_job
    assert "Python" in top_job["matched_skills"] or "SQL" in top_job["matched_skills"]


def test_recommended_jobs_unauthorized(client):
    resp = client.get("/api/jobs/recommended")
    assert resp.status_code in (401, 403)
