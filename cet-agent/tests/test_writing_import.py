import io
import zipfile

import httpx
import pypdfium2 as pdfium
import pytest
from fastapi import FastAPI
from PIL import Image

from backend.api import writing
from backend.writing import essay_import


@pytest.fixture
async def client():
    app = FastAPI()
    app.include_router(writing.router, prefix="/api")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        yield client


async def upload(client, name, data, *, target="essay"):
    return await client.post("/api/writing/import", files={"file": (name, data)}, data={"target": target})


def word_file(content: str) -> bytes:
    result = io.BytesIO()
    with zipfile.ZipFile(result, mode="w") as document:
        document.writestr("word/document.xml", content)
    return result.getvalue()


def pdf_with_text(text: str) -> bytes:
    stream = f"BT /F1 18 Tf 40 140 Td ({text}) Tj ET".encode("ascii")
    objects = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 440 210] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream",
    )
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{i} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    startxref = len(pdf)
    pdf.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{startxref}\n%%EOF\n".encode("ascii"))
    return bytes(pdf)


@pytest.mark.asyncio
async def test_extracts_word_paragraphs_and_preserves_the_students_spelling(client):
    content = """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
    <w:body>
      <w:p><w:r><w:t>My frend</w:t></w:r><w:r><w:t xml:space="preserve"> writes daily.</w:t></w:r></w:p>
      <w:p><w:r><w:t>This is my second paragraph.</w:t></w:r></w:p>
    </w:body></w:document>"""
    response = await upload(client, "draft.DOCX", word_file(content))
    assert response.status_code == 200
    assert response.json() == {
        "text": "My frend writes daily.\n\nThis is my second paragraph.",
        "used_ocr": False,
        "unreadable_pages": [],
    }


@pytest.mark.asyncio
async def test_handles_text_encoding_and_different_topic_and_body_limits(client):
    response = await upload(client, "topic.txt", "写作题目\r\nLearning by doing".encode("utf-16"), target="topic")
    assert response.json()["text"] == "写作题目\nLearning by doing"
    long_text = b"a" * 4001
    assert (await upload(client, "topic.txt", long_text, target="topic")).status_code == 413
    assert (await upload(client, "essay.txt", long_text)).status_code == 200


@pytest.mark.asyncio
async def test_text_pdf_needs_no_ocr_and_mixed_pdf_reports_an_unread_page(client, monkeypatch):
    text_pdf = pdf_with_text("Practice takes time.")
    result = await upload(client, "text.pdf", text_pdf)
    assert result.json()["text"] == "Practice takes time."
    assert result.json()["used_ocr"] is False

    with pdfium.PdfDocument(text_pdf) as document:
        scan = document.new_page(400, 300)
        scan.close()
        blank = document.new_page(400, 300)
        blank.close()
        file = io.BytesIO()
        document.save(file)
    answers = iter(["This is the scanned page.", ""])

    def recognize(image, _deadline):
        assert image.startswith(b"\x89PNG\r\n\x1a\n")
        return next(answers)

    monkeypatch.setattr(essay_import, "_recognize", recognize)
    result = await upload(client, "mixed.pdf", file.getvalue())
    assert result.status_code == 200
    assert result.json() == {
        "text": "Practice takes time.\n\nThis is the scanned page.",
        "used_ocr": True,
        "unreadable_pages": [3],
    }


@pytest.mark.asyncio
async def test_routes_real_images_to_ocr_and_rejects_unusable_files(client, monkeypatch):
    picture = io.BytesIO()
    Image.new("RGB", (200, 300), "white").save(picture, format="JPEG")
    monkeypatch.setattr(essay_import, "_recognize", lambda *_: "This came from a photo.")
    result = await upload(client, "photo.jpeg", picture.getvalue())
    assert result.status_code == 200 and result.json()["used_ocr"] is True
    assert result.json()["text"] == "This came from a photo."
    assert (await upload(client, "photo.png", picture.getvalue())).status_code == 422
    assert (await upload(client, "old.doc", b"data")).status_code == 415
    assert (await upload(client, "empty.txt", b"")).status_code == 422
    assert (await upload(client, "broken.pdf", b"%PDF-1.4\ninvalid")).status_code == 422
    monkeypatch.setattr(writing, "MAX_FILE_BYTES", 8)
    assert (await upload(client, "too-large.txt", b"a" * 9)).status_code == 413
