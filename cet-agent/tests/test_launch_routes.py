"""Browser entry points for both processes started by run_pronunciation.py."""

import pytest
from fastapi.testclient import TestClient


def test_web_entry():
    from backend.main import app

    client = TestClient(app, follow_redirects=False)
    response = client.get("/")
    assert response.status_code == 302
    assert response.headers["location"] == "/vocab/#/"
    assert client.get("/favicon.ico").status_code == 204


@pytest.fixture
def worker():
    pytest.importorskip("numpy")
    pytest.importorskip("parselmouth")
    pytest.importorskip("pocketsphinx")
    from speech_service.app import app

    return TestClient(app, follow_redirects=False)


@pytest.mark.parametrize("port", [8000, 18793])
def test_worker_forwards_browsers_to_launched_web_app(monkeypatch, worker, port):
    monkeypatch.setenv("CET_WEB_PORT", str(port))
    response = worker.get("/", headers={"Host": "example.invalid"})
    assert response.status_code == 302
    assert response.headers["location"] == f"http://127.0.0.1:{port}/vocab/#/"
    assert response.headers["cache-control"] == "no-store"
    assert worker.get("/favicon.ico").status_code == 204
    assert worker.get("/health").json()["status"] == "ok"
    assert worker.get("/unknown").status_code == 404


@pytest.mark.parametrize("port", [None, "0", "65536", "8000@example.invalid"])
def test_standalone_worker_shows_status_without_redirect(monkeypatch, worker, port):
    if port is None:
        monkeypatch.delenv("CET_WEB_PORT", raising=False)
    else:
        monkeypatch.setenv("CET_WEB_PORT", port)
    response = worker.get("/")
    assert response.status_code == 200
    assert response.json() == worker.get("/health").json()
