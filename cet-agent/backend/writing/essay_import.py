"""Extract editable essay text from uploaded files on the app server."""

from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
import zlib
from collections.abc import Iterator
from pathlib import Path
from threading import Lock
from xml.etree.ElementTree import ParseError

import pypdfium2 as pdfium
from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_FILE_BYTES = 12 * 1024 * 1024
MAX_PDF_PAGES = 12
MAX_IMAGE_PIXELS = 50_000_000
MAX_OCR_EDGE = 3200
IMAGE_TYPES = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
SUPPORTED_EXTENSIONS = frozenset((*IMAGE_TYPES, ".pdf", ".docx", ".txt"))
PDFIUM_LOCK = Lock()
WORD_NAMESPACES = (
    "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "http://purl.oclc.org/ooxml/wordprocessingml/main",
)


class EssayImportError(Exception):
    def __init__(self, detail: str, status: int = 422):
        super().__init__(detail)
        self.status = status


def _clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    text = "".join(char for char in text if char.isprintable() or char in "\n\t")
    return re.sub(r"\n{3,}", "\n\n", "\n".join(line.rstrip() for line in text.split("\n"))).strip()


def _has_text(text: str) -> bool:
    return any(char.isalnum() for char in text)


def _decode_text(data: bytes) -> str:
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        content = data.decode(encoding)
    except UnicodeDecodeError as error:
        raise EssayImportError("无法读取 TXT 的编码，请另存为 UTF-8 后重试。") from error
    if "\x00" in content:
        raise EssayImportError("无法读取此 TXT，请另存为 UTF-8 纯文本后重试。")
    return content


def _read_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as document:
            info = document.getinfo("word/document.xml")
            if info.file_size > 2 * 1024 * 1024:
                raise EssayImportError("Word 文档内容过大，请只保留本篇作文。", 413)
            root = fromstring(document.read(info), forbid_dtd=True)
    except (zipfile.BadZipFile, KeyError, RuntimeError, ParseError, DefusedXmlException, zlib.error) as error:
        raise EssayImportError("无法读取此 Word 文档，请重新另存为 DOCX 后上传。") from error

    namespace = next((ns for ns in WORD_NAMESPACES if root.tag == f"{{{ns}}}document"), "")
    if not namespace or (body := root.find(f"{{{namespace}}}body")) is None:
        raise EssayImportError("无法读取此 Word 文档的正文。")
    tags = {f"{{{namespace}}}{name}": value for name, value in (
        ("t", None), ("tab", "\t"), ("br", "\n"), ("cr", "\n"),
    )}
    paragraphs: list[str] = []
    for paragraph in body.iter(f"{{{namespace}}}p"):
        runs = [
            (element.text or "") if tags[element.tag] is None else tags[element.tag]
            for element in paragraph.iter() if element.tag in tags
        ]
        if runs:
            paragraphs.append("".join(runs))
    return "\n\n".join(paragraphs)


def _encode_image(image: Image.Image) -> bytes:
    image.thumbnail((MAX_OCR_EDGE, MAX_OCR_EDGE), Image.Resampling.LANCZOS)
    # Photos and transparent screenshots both become conventional images for OCR.
    background = Image.new("RGB", image.size, "white")
    rgba = image.convert("RGBA")
    background.paste(rgba, mask=rgba.getchannel("A"))
    buffer = io.BytesIO()
    background.save(buffer, format="PNG")
    return buffer.getvalue()


def _read_image(data: bytes, extension: str) -> bytes:
    try:
        with Image.open(io.BytesIO(data), formats=[IMAGE_TYPES[extension]]) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise EssayImportError("图片分辨率过高，请裁剪到作文区域后重试。", 413)
            with ImageOps.exif_transpose(image) as oriented:
                return _encode_image(oriented)
    except Image.DecompressionBombError as error:
        raise EssayImportError("图片分辨率过高，请裁剪到作文区域后重试。", 413) from error
    except (UnidentifiedImageError, OSError, ValueError) as error:
        raise EssayImportError("无法打开此图片，请重新保存为 JPG、PNG 或 WebP 后上传。") from error


def _pdf_pages(data: bytes) -> Iterator[tuple[int, str | bytes]]:
    if b"%PDF-" not in data[:1024]:
        raise EssayImportError("该文件内容与 PDF 格式不符。")
    # PDFium serializes library access through one lock, even for different files.
    with PDFIUM_LOCK:
        try:
            document = pdfium.PdfDocument(data)
        except pdfium.PdfiumError as error:
            raise EssayImportError("无法打开此 PDF，请检查文件是否受密码保护或已损坏。") from error
    try:
        with PDFIUM_LOCK:
            count = len(document)
        if count > MAX_PDF_PAGES:
            raise EssayImportError(f"PDF 最多 {MAX_PDF_PAGES} 页，请截取作文所在的页面。", 413)
        for index in range(count):
            with PDFIUM_LOCK:
                page = document[index]
                try:
                    text_page = page.get_textpage()
                    try:
                        text = text_page.get_text_bounded()
                    finally:
                        text_page.close()
                    if _has_text(text):
                        content: str | bytes = text
                    else:
                        longest_edge = max(page.get_size())
                        if longest_edge <= 0:
                            raise EssayImportError(f"PDF 第 {index + 1} 页尺寸无效。")
                        bitmap = page.render(scale=min(2.5, MAX_OCR_EDGE / longest_edge))
                        try:
                            content = _encode_image(bitmap.to_pil())
                        finally:
                            bitmap.close()
                finally:
                    page.close()
            yield index + 1, content
    except pdfium.PdfiumError as error:
        raise EssayImportError("无法读取此 PDF 的页面，请重新导出后上传。") from error
    finally:
        with PDFIUM_LOCK:
            document.close()


def _recognize(image: bytes, deadline: float) -> str:
    commands = []
    if sys.platform == "darwin":
        commands.append([sys.executable, str(Path(__file__).with_name("essay_ocr.py"))])
    tesseract = shutil.which("tesseract")
    if not tesseract and sys.platform == "win32":
        bundled = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Tesseract-OCR/tesseract.exe"
        if bundled.is_file():
            tesseract = str(bundled)
    if tesseract:
        commands.append([tesseract, "stdin", "stdout", "-l", "eng", "--psm", "3",
                         "-c", "load_system_dawg=0", "-c", "load_freq_dawg=0"])
    if not commands:
        raise EssayImportError("服务器尚未启用图片文字识别，请上传带文字层的 PDF、DOCX 或 TXT。", 503)
    timed_out = False
    for command in commands:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            result = subprocess.run(command, input=image, capture_output=True, check=True,
                                    timeout=min(15, remaining))
        except subprocess.TimeoutExpired:
            timed_out = True
            continue
        except (subprocess.CalledProcessError, OSError):
            continue
        return result.stdout.decode("utf-8", errors="replace")
    if timed_out or time.monotonic() >= deadline:
        raise EssayImportError("识别耗时较长，请裁剪图片或减少扫描页数后重试。", 504)
    raise EssayImportError("文字识别暂时无法完成，请换一张清晰图片或上传文档。", 503)


def extract_essay(data: bytes, filename: str, *, max_chars: int) -> dict:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise EssayImportError("请选择 JPG、PNG、WebP、PDF、DOCX 或 TXT 文件。", 415)
    if not data:
        raise EssayImportError("文件为空，请重新选择。")

    deadline = time.monotonic() + 45
    used_ocr = False
    unreadable_pages: list[int] = []
    if extension in IMAGE_TYPES:
        used_ocr = True
        raw = _recognize(_read_image(data, extension), deadline)
    elif extension == ".pdf":
        pages = _pdf_pages(data)
        try:
            paragraphs = []
            for number, content in pages:
                if isinstance(content, bytes):
                    used_ocr = True
                    content = _recognize(content, deadline)
                if _has_text(content):
                    paragraphs.append(content)
                else:
                    unreadable_pages.append(number)
            raw = "\n\n".join(paragraphs)
        finally:
            pages.close()
    elif extension == ".docx":
        raw = _read_docx(data)
    else:
        raw = _decode_text(data)

    text = _clean_text(raw)
    if not _has_text(text):
        message = "未识别到文字，请裁剪到作文区域并重新上传清晰照片。" if used_ocr else "这个文件没有可读取的文字，请检查文件内容。"
        raise EssayImportError(message)
    if len(text) > max_chars:
        raise EssayImportError(f"提取的文字超过 {max_chars} 个字符，请截取需要评审的内容。", 413)
    return {"text": text, "used_ocr": used_ocr, "unreadable_pages": unreadable_pages}
