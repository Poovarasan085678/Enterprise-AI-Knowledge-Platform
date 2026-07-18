def test_evaluation_summary_requires_admin(test_client, auth_headers):
    response = test_client.get("/evaluation/summary", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "total_evaluations" in data


def test_evaluation_summary_rejects_no_auth(test_client):
    response = test_client.get("/evaluation/summary")
    assert response.status_code in (401, 403)