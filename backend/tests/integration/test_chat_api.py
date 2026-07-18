def test_chat_conversational_no_llm_needed(test_client, auth_headers):
    """
    Uses a conversational query so the Router skips retrieval + LLM —
    keeps this test fast and independent of model load time.
    """
    response = test_client.post(
        "/chat/",
        json={"query": "hi", "session_id": None, "top_k": 5},
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert data["sources"] == []


def test_chat_requires_auth(test_client):
    response = test_client.post(
        "/chat/",
        json={"query": "hi", "session_id": None, "top_k": 5},
    )
    assert response.status_code in (401, 403)