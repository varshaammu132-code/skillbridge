"""Tests for AI Career Assistant Chat."""


def test_ai_chat_endpoint(client, auth_headers):
    headers = auth_headers(email="chat_user1@example.com")

    # Create resume so context exists
    client.post(
        "/api/resumes",
        json={
            "name": "Jordan",
            "email": "jordan@example.com",
            "skills": ["JavaScript", "React"],
        },
        headers=headers,
    )

    # Chat request
    chat_resp = client.post(
        "/api/ai/chat",
        json={
            "message": "What should I prepare for a React developer interview?",
            "conversation_history": [],
            "context_role": "Frontend Developer",
        },
        headers=headers,
    )
    assert chat_resp.status_code == 200
    body = chat_resp.json()
    assert "response" in body
    assert len(body["response"]) > 10
    assert "suggested_followups" in body
    assert len(body["suggested_followups"]) > 0


def test_ai_chat_unauthorized(client):
    chat_resp = client.post(
        "/api/ai/chat",
        json={"message": "Hello AI Assistant"},
    )
    assert chat_resp.status_code in (401, 403)
