import pytest
from fastapi.testclient import TestClient
from backend.app.models.user import User, UserRole
from backend.app.security.auth import get_password_hash, create_access_token
from backend.app.services.text_to_sql_service import validate_sql

@pytest.fixture(scope="session")
def candidate_headers(db_session):
    cand = db_session.query(User).filter(User.email == "test_cand_ai@test.com").first()
    if not cand:
        cand = User(
            email="test_cand_ai@test.com",
            hashed_password=get_password_hash("password123"),
            role=UserRole.CANDIDATE,
            is_active=True
        )
        db_session.add(cand)
        db_session.commit()
    token = create_access_token({"sub": cand.email, "role": cand.role.value})
    return {"Authorization": f"Bearer {token}"}


def test_public_ai_assistant_general_inquiry(client: TestClient):
    """Test public visitor query about the company."""
    res = client.post("/api/v1/ai/assistant/chat", json={"message": "Tell me about Prashant Group Pune"})
    assert res.status_code == 200
    data = res.json()
    assert "response" in data
    assert len(data["response"]) > 10
    assert "suggested_actions" in data


def test_public_ai_assistant_empty_message(client: TestClient):
    """Test that empty queries are rejected."""
    res = client.post("/api/v1/ai/assistant/chat", json={"message": "   "})
    assert res.status_code == 400


def test_admin_sql_requires_authentication(client: TestClient):
    """Unauthenticated requests must be rejected with 401."""
    res = client.post("/api/v1/ai/admin-sql/chat", json={"question": "How many workers are registered?"})
    assert res.status_code == 401


def test_admin_sql_forbids_non_admin(client: TestClient, candidate_headers):
    """Non-admin users (e.g. candidates or workers) must receive 403 Forbidden."""
    res = client.post(
        "/api/v1/ai/admin-sql/chat",
        headers=candidate_headers,
        json={"question": "Show all salary records"}
    )
    assert res.status_code == 403
    assert "strictly restricted to Admin" in res.json().get("detail", "")


def test_admin_sql_validation_blocks_non_dql():
    """Verify SQLGlot strict DQL validation blocks non-SELECT queries."""
    # Test INSERT
    valid, err, _ = validate_sql("INSERT INTO users (email) VALUES ('hacked@bad.com');")
    assert not valid
    assert "Forbidden SQL statement" in err or "DQL Security Violation" in err

    # Test UPDATE
    valid, err, _ = validate_sql("UPDATE users SET is_active = false;")
    assert not valid
    assert "Forbidden SQL statement" in err or "DQL Security Violation" in err

    # Test DELETE
    valid, err, _ = validate_sql("DELETE FROM attendances WHERE id = 1;")
    assert not valid
    assert "Forbidden SQL statement" in err or "DQL Security Violation" in err

    # Test DROP
    valid, err, _ = validate_sql("DROP TABLE worker_profiles CASCADE;")
    assert not valid
    assert "Forbidden SQL statement" in err or "DQL Security Violation" in err


def test_admin_sql_validation_allows_safe_select():
    """Verify safe SELECT queries parse cleanly."""
    valid, err, parsed = validate_sql("SELECT COUNT(*) AS total_workers FROM worker_profiles;")
    assert valid is True
    assert err is None
    assert parsed is not None


def test_admin_sql_schema_hallucination_detection():
    """Verify that hallucinated tables and columns raise schema errors."""
    valid, err, _ = validate_sql("SELECT * FROM non_existent_table;")
    assert not valid
    assert "Referenced table 'non_existent_table' does not exist" in err

    valid, err, _ = validate_sql("SELECT users.fake_col FROM users;")
    assert not valid
    assert "Column 'fake_col' does not exist in table 'users'" in err


def test_admin_sql_chat_endpoint_flow(client: TestClient, admin_headers):
    """Test full Text-to-SQL endpoint execution for Admin."""
    res = client.post(
        "/api/v1/ai/admin-sql/chat",
        headers=admin_headers,
        json={"question": "How many users are currently registered in the system?"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert "generated_sql" in data
    assert "response" in data
    assert data["generated_sql"].upper().startswith("SELECT")


def test_admin_sql_history_and_clear(client: TestClient, admin_headers):
    """Test conversation history inspection and reset."""
    hist_res = client.get("/api/v1/ai/admin-sql/history", headers=admin_headers)
    assert hist_res.status_code == 200
    assert "history" in hist_res.json()

    clear_res = client.post("/api/v1/ai/admin-sql/clear", headers=admin_headers)
    assert clear_res.status_code == 200
    assert "cleared successfully" in clear_res.json()["message"]
