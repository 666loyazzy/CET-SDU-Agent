from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api import pronunciation, speaking


def test_pronunciation_and_live_conversation_have_separate_routes(tmp_path, monkeypatch):
    monkeypatch.setattr(pronunciation.settings, "data_dir", tmp_path)
    app = FastAPI()
    app.include_router(speaking.router, prefix="/api")
    app.include_router(pronunciation.router, prefix="/api")
    with TestClient(app) as client:
        assert client.get("/api/speaking/topics").status_code == 200
        catalog = client.get("/api/pronunciation/catalog")
        assert catalog.status_code == 200
        assert len(catalog.json()["exercises"]) == 36
        assert client.get("/api/speaking/catalog").status_code == 404
