import pytest
from fastapi.testclient import TestClient
from main import app
from db.database import SessionLocal, engine, Base
from models.schemas import User, IngestedFile, GoogleOAuthToken
from routers.auth import create_access_token
from datetime import datetime, timedelta
import io

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    # Create test user
    db = SessionLocal()
    user = db.query(User).filter(User.email == "testrecruiter@polaris.ai").first()
    if not user:
        user = User(
            email="testrecruiter@polaris.ai",
            full_name="Test Recruiter",
            auth_provider="local"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    db.close()
    yield

def get_auth_headers():
    db = SessionLocal()
    user = db.query(User).filter(User.email == "testrecruiter@polaris.ai").first()
    token_data = {"user_id": user.id, "email": user.email}
    token = create_access_token(token_data)
    db.close()
    return {"Authorization": f"Bearer {token}"}

def test_google_connect_status_disconnect():
    headers = get_auth_headers()
    
    # 1. Connect
    connect_payload = {
        "access_token": "ya29.fake_token_value_for_testing_12345",
        "expires_in": 3600,
        "email": "googleuser@polaris.ai"
    }
    res = client.post("/api/auth/google/connect", json=connect_payload, headers=headers)
    assert res.status_code == 200
    assert res.json()["success"] is True
    
    # 2. Status
    res = client.get("/api/auth/google/status", headers=headers)
    assert res.status_code == 200
    status_data = res.json()
    assert status_data["connected"] is True
    assert status_data["email"] == "googleuser@polaris.ai"
    assert status_data["expired"] is False
    
    # 3. Disconnect
    res = client.post("/api/auth/google/disconnect", headers=headers)
    assert res.status_code == 200
    assert res.json()["success"] is True
    
    # 4. Status Check after disconnect
    res = client.get("/api/auth/google/status", headers=headers)
    assert res.status_code == 200
    assert res.json()["connected"] is False

def test_upload_local_files_and_history():
    headers = get_auth_headers()
    
    # Clean old history
    db = SessionLocal()
    user = db.query(User).filter(User.email == "testrecruiter@polaris.ai").first()
    db.query(IngestedFile).filter(IngestedFile.user_id == user.id).delete()
    db.commit()
    db.close()
    
    # 1. Get history (should be empty)
    res = client.get("/api/ingest/files", headers=headers)
    assert res.status_code == 200
    assert len(res.json()) == 0
    
    # 2. Upload
    dummy_resume = io.BytesIO(b"Candidate Profile: Alice Smith\nPython Developer\n5 years experience.")
    dummy_resume.name = "Alice_Smith_Resume.pdf"
    
    res = client.post(
        "/api/ingest/upload",
        files=[("files", ("Alice_Smith_Resume.pdf", dummy_resume, "application/pdf"))],
        data={"template_id": "general", "jd_text": "Need python dev"},
        headers=headers
    )
    assert res.status_code == 200
    assert res.json()["success"] is True
    assert res.json()["count"] == 1
    
    # 3. Get history (should show 1 queued file)
    res = client.get("/api/ingest/files", headers=headers)
    assert res.status_code == 200
    history_data = res.json()
    assert len(history_data) == 1
    file_record = history_data[0]
    assert file_record["filename"] == "Alice_Smith_Resume.pdf"
    assert file_record["source"] == "Local"
    assert file_record["status"] in ["Queued", "Processing", "Completed", "Failed"]
    
    # 4. Reprocess file
    file_id = file_record["id"]
    res = client.post(
        f"/api/ingest/files/{file_id}/reprocess",
        data={"template_id": "general", "jd_text": "Need python dev"},
        headers=headers
    )
    assert res.status_code == 200
    assert res.json()["success"] is True
    
    # 5. Delete file
    res = client.delete(f"/api/ingest/files/{file_id}", headers=headers)
    assert res.status_code == 200
    assert res.json()["success"] is True
    
    # 6. Verify deleted
    res = client.get("/api/ingest/files", headers=headers)
    assert len(res.json()) == 0
