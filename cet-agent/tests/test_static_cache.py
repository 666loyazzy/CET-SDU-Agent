import httpx
import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from backend.main import cache_responses


@pytest.fixture
async def client(tmp_path):
    files = {
        "index.html": b"<html>Current application</html>",
        "manifest.webmanifest": b"{}",
        "assets/app-CvXy_123.js": b"export const app = 1",
        "assets/style-B4cD6eF8.css": b"body{color:black}",
        "assets/app-CvXy_123.json": b"{}",
        "assets/plain.js": b"window.example = 1",
        "vendor/core.25ae938cb4fe282c.min.js": b"window.core = 1",
        "models/jellyfish/model.model3.json": b'{"Version":3}',
        "models/jellyfish/model-deadbeef.model3.json": b'{"Version":3}',
        "models/jellyfish/texture_00.png": b"unversioned texture",
        "models/jellyfish/texture_00.97af48c1.webp": b"versioned texture",
        "models/jellyfish/texture_01-10ab20cd.png": b"versioned texture two",
        "models/jellyfish/model.moc3": b"unversioned moc",
    }
    for name, content in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    app = FastAPI()
    app.middleware("http")(cache_responses)

    @app.api_route("/api/private", methods=["GET", "POST"])
    async def api_response():
        return JSONResponse({"private": True}, headers={"Cache-Control": "public, max-age=86400"})

    @app.get("/api/stream")
    @app.get("/vocab/events")
    async def events():
        async def chunks():
            yield "event: text\ndata: first\n\n"
            yield "event: done\ndata: {}\n\n"
        return StreamingResponse(chunks(), media_type="text/event-stream")

    @app.get("/vocabulary")
    async def unrelated():
        return JSONResponse({}, headers={"Cache-Control": "private, max-age=20"})

    app.mount("/vocab", StaticFiles(directory=tmp_path, html=True))
    app.mount("/static", StaticFiles(directory=tmp_path, html=True))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as http:
        yield http


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/vocab/", "/vocab/index.html", "/static/index.html",
    "/vocab/manifest.webmanifest", "/vocab/models/jellyfish/model.model3.json",
    "/vocab/models/jellyfish/model-deadbeef.model3.json", "/vocab/assets/app-CvXy_123.json"])
async def test_entry_documents_and_manifests_are_revalidated(client, path):
    response = await client.get(path)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-cache"
    assert "etag" in response.headers and "no-store" not in response.headers["cache-control"]
    cached = await client.get(path, headers={"If-None-Match": response.headers["etag"]})
    assert cached.status_code == 304 and cached.content == b""
    assert cached.headers["cache-control"] == "no-cache"


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/vocab/assets/app-CvXy_123.js", "/vocab/assets/style-B4cD6eF8.css",
    "/vocab/models/jellyfish/texture_00.97af48c1.webp", "/static/models/jellyfish/texture_01-10ab20cd.png",
    "/vocab/vendor/core.25ae938cb4fe282c.min.js"])
async def test_content_hashed_assets_are_immutable(client, path):
    response = await client.get(path)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert "pragma" not in response.headers and "expires" not in response.headers


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/vocab/models/jellyfish/texture_00.png",
    "/vocab/models/jellyfish/model.moc3", "/vocab/assets/plain.js"])
async def test_unversioned_assets_keep_etag_and_short_freshness(client, path):
    response = await client.get(path)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "public, max-age=300, must-revalidate"
    assert "last-modified" in response.headers and "etag" in response.headers
    cached = await client.get(path, headers={"If-None-Match": response.headers["etag"]})
    assert cached.status_code == 304 and cached.content == b""
    assert cached.headers["cache-control"] == response.headers["cache-control"]
    head = await client.head(path)
    assert head.status_code == 200 and head.headers["cache-control"] == response.headers["cache-control"]


@pytest.mark.asyncio
@pytest.mark.parametrize("method,path", [("GET", "/api/private"), ("POST", "/api/private"),
    ("GET", "/api/missing"), ("GET", "/vocab/assets/missing-deadbeef.js")])
async def test_api_and_missing_assets_are_never_cached(client, method, path):
    response = await client.request(method, path)
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["pragma"] == "no-cache"


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/api/stream", "/vocab/events"])
async def test_sse_is_neither_cached_nor_compressed(client, path):
    response = await client.get(path, headers={"Accept-Encoding": "gzip"})
    assert response.headers["cache-control"] == "no-store"
    assert "content-encoding" not in response.headers
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text == "event: text\ndata: first\n\nevent: done\ndata: {}\n\n"


@pytest.mark.asyncio
async def test_static_prefix_is_path_segment_scoped(client):
    response = await client.get("/vocabulary")
    assert response.headers["cache-control"] == "private, max-age=20"


@pytest.mark.asyncio
async def test_changed_model_manifest_is_returned_instead_of_stale_304(client, tmp_path):
    path = "/vocab/models/jellyfish/model.model3.json"
    before = await client.get(path)
    content = '{"Version":3,"FileReferences":{"Textures":["texture_00.newhash.webp"]}}'
    (tmp_path / "models/jellyfish/model.model3.json").write_text(content, encoding="utf-8")
    after = await client.get(path, headers={"If-None-Match": before.headers["etag"]})
    assert after.status_code == 200 and after.text == content
    assert after.headers["etag"] != before.headers["etag"]
    assert after.headers["cache-control"] == "no-cache"
