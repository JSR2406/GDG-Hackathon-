"""No network or pretrained provider calls; synthetic fixture abstention tests."""
from io import BytesIO
import os
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app
from app.services.gemini_agent import get_gemini_analyzer

client = TestClient(app)

def session():
    response = client.post("/api/v1/users/demo-session", json={"consent_synthetic": True})
    assert response.status_code == 200
    data = response.json()
    return data["id"], {"Authorization": "Bearer " + data["access_token"]}

def fixture():
    buffer = BytesIO()
    Image.new("RGB", (20, 20), color=(43, 100, 50)).save(buffer, format="PNG")
    return buffer.getvalue()

def test_provider_disabled_even_if_key_environment_is_present(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key-never-used")
    result = get_gemini_analyzer().unknown_result()
    assert result["status"] == "unknown"
    assert result["confidence"] is None
    assert result["category"] is None
    assert result["source"] == "provider_disabled"

def test_synthetic_image_no_filename_guess_no_storage_or_item():
    user_id, headers = session()
    endpoint = f"/api/v1/items/users/{user_id}/items/upload-photo"
    image = fixture()
    for filename in ["engineering_textbook.png", "lab_coat.png"]:
        response = client.post(endpoint, headers=headers, files={"file": (filename, image, "image/png")}, data={"consent_synthetic": "true"})
        assert response.status_code == 200
        result = response.json()
        assert result["item_name"] is None
        assert result["confidence"] is None
        assert result["status"] == "unknown"
    assert client.get(f"/api/v1/items/users/{user_id}/items", headers=headers).json() == []
    assert client.get("/uploads/engineering_textbook.png").status_code == 404

@pytest.mark.parametrize("payload,mime,consent,status", [
    (b"not a photo", "image/png", "true", 400),
    (b"dummy", "text/plain", "true", 415),
    (fixture(), "image/png", "false", 400),
    (fixture(), "image/jpeg", "true", 400),
    (b"x" * (2 * 1024 * 1024 + 1), "image/png", "true", 413),
])
def test_invalid_unconsented_or_oversize_records_are_rejected(payload, mime, consent, status):
    user_id, headers = session()
    response = client.post(f"/api/v1/items/users/{user_id}/items/upload-photo", headers=headers,
                           files={"file": ("fixture.png", payload, mime)}, data={"consent_synthetic": consent})
    assert response.status_code == status
    assert client.get(f"/api/v1/items/users/{user_id}/items", headers=headers).json() == []
