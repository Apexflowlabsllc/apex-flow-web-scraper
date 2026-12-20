"""Bounded document uploads for the REST and MCP adapters."""
import asyncio
import base64
import binascii
import json
import shutil
from pathlib import PurePath
from urllib.parse import quote

from aiohttp import web

from .firecrawl_api import _bool, _int, _strings, _unknown, document_from_result, fc_error
from .parser import parse
from .policy import ScrapeError

MAX_FILE = 8_000_000
MCP_MAX_FILE = 32_000  # Fits the shared 50 KB MCP JSON request limit after base64 encoding.
MAX_OPTIONS = 40_000
DOCUMENTS = {
    "pdf": ("application/pdf",),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document",),
    "html": ("text/html", "application/xhtml+xml"),
    "txt": ("text/plain",),
}
IMAGES = {"png": ("image/png",), "jpeg": ("image/jpeg",), "tiff": ("image/tiff",), "webp": ("image/webp",)}
EXTENSIONS = {"html": ("html", "htm", "xhtml"), "jpeg": ("jpeg", "jpg"), "tiff": ("tiff", "tif")}
FORMATS = {"markdown", "html", "rawHtml", "links", "images", "summary"}


def _file_type(name, kind):
    suffix = PurePath(name).suffix.lower().lstrip(".")
    mime = kind.lower().split(";", 1)[0].strip()
    for key, types in (DOCUMENTS | IMAGES).items():
        if suffix in EXTENSIONS.get(key, (key,)) or mime in types:
            return key, types[0]
    raise ScrapeError("unsupported_content", "Supported uploads are PDF, DOCX, HTML, text and images.")


async def _ocr(body):
    executable = shutil.which("tesseract")
    if executable is None:
        raise ScrapeError("ocr_unavailable", "Install tesseract to parse images.")
    process = await asyncio.create_subprocess_exec(
        executable, "stdin", "stdout", stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        out, _ = await process.communicate(body)
        if process.returncode or len(out) > 500_000:
            raise ScrapeError("parse_failed", "Image OCR failed or exceeded its output limit.")
        return out.decode("utf-8", "replace").strip()
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


async def _document(body, name, kind, options):
    if not body:
        return fc_error(400, "The file was empty.", "invalid_request")
    if not isinstance(options, dict):
        return fc_error(400, "options must be a JSON object.", "invalid_request")
    try:
        _unknown(options, {"formats", "onlyMainContent", "includeTags", "excludeTags", "redactPII", "timeout", "parsers"})
        formats = _strings(options, "formats", len(FORMATS)) if "formats" in options else ["markdown"]
        if not formats or set(formats) - FORMATS:
            return fc_error(400, "Choose markdown, html, rawHtml, links, images or summary.", "unsupported_feature")
        only_main = _bool(options, "onlyMainContent") is not False
        _bool(options, "redactPII")
        include = _strings(options, "includeTags")
        exclude = _strings(options, "excludeTags")
        timeout = _int(options, "timeout", 1000, 300_000, "milliseconds") or 30_000
        settings = options.get("parsers", ["pdf"])
        if not isinstance(settings, list) or len(settings) != 1:
            return fc_error(400, "One PDF parser is supported.", "unsupported_feature")
        pdf = {"type": "pdf"} if settings[0] == "pdf" else settings[0]
        if not isinstance(pdf, dict) or pdf.get("type") != "pdf" or pdf.get("mode") not in (None, "fast", "auto"):
            return fc_error(400, "PDF parsing uses the embedded text layer.", "unsupported_feature")
        _unknown(pdf, {"type", "mode", "pages", "pageMarkers", "maxPages"})
        show_pages = _bool(pdf, "pages")
        markers = _bool(pdf, "pageMarkers")
        max_pages = _int(pdf, "maxPages", 1, 100)
        format, content_type = _file_type(name, kind)
        async with asyncio.timeout(timeout / 1000):
            if format in IMAGES:
                content = await _ocr(body)
                result = {"markdown": content, "text": content, "kind": "image"}
            elif format == "txt":
                content = body.decode("utf-8", "replace")[:500_000]
                result = {"markdown": content, "text": content, "kind": "text"}
            else:
                result = await parse(body, "https://upload.invalid/" + quote(name, safe=""), content_type,
                                     only_main=only_main, include_tags=include, exclude_tags=exclude,
                                     pdf_max_pages=max_pages, process_timeout=min(timeout / 1000, 30))
        pages = [{"pageNumber": item["page"], "markdown": item["text"]} for item in result.pop("pages", [])]
        if pdf.get("mode") == "fast" and pages and not any(page["markdown"].strip() for page in pages):
            return fc_error(422, "The PDF has no embedded text layer.", "ocr_unavailable")
        if _bool(options, "redactPII"):
            from .parity import redact
            for page in pages:
                page["markdown"] = redact(page["markdown"])
        if markers and pages:
            result["markdown"] = "\n\n".join(f"<!-- page {page['pageNumber']} -->\n{page['markdown']}" for page in pages)
        if format == "html" and "rawHtml" in formats:
            result["raw_html"] = body.decode("utf-8", "replace")
        data = document_from_result(result, formats, body=options)
    except TimeoutError:
        return fc_error(408, "Document parsing exceeded the timeout.", "timeout")
    except ValueError as exc:
        return fc_error(400, str(exc), getattr(exc, "code", "invalid_request"))
    except ScrapeError as exc:
        return fc_error({"ocr_unavailable": 501, "unsupported_content": 415, "parser_timeout": 408}.get(exc.code, 422),
                        str(exc), exc.code)
    data["metadata"] = {"source": name, "title": result.get("title", ""), "kind": result["kind"]}
    if format in IMAGES:
        data["metadata"]["ocr"] = True
    if show_pages and pages:
        data["pages"] = pages
    reply = {"success": True, "data": data}
    if pages and not (result.get("text") or "").strip():
        reply["warning"] = "This PDF has no embedded text layer. PDF OCR is required."
    return web.json_response(reply)


async def _read_part(part, limit):
    data = bytearray()
    while chunk := await part.read_chunk():
        data.extend(chunk)
        if len(data) > limit:
            raise web.HTTPRequestEntityTooLarge(max_size=limit, actual_size=len(data))
    return bytes(data)


def install(app):
    async def handle(request):
        if request.content_type != "multipart/form-data":
            return fc_error(400, "Send multipart form data with a file field.", "invalid_request")
        if request.content_length and request.content_length > MAX_FILE + MAX_OPTIONS + 8192:
            return fc_error(413, "Files must be 8 MB or smaller.", "request_too_large")
        body, name, kind, options, seen = b"", "upload.txt", "text/plain", {}, set()
        try:
            async with asyncio.timeout(30):
                async for part in await request.multipart():
                    field = getattr(part, "name", None)
                    if field not in {"file", "options"} or field in seen:
                        return fc_error(400, "Send one file and at most one options field.", "invalid_request")
                    seen.add(field)
                    if field == "file":
                        body = await _read_part(part, MAX_FILE)
                        name = (part.filename or name)[:255]
                        kind = part.headers.get("Content-Type", "application/octet-stream")
                    else:
                        options = json.loads(await _read_part(part, MAX_OPTIONS))
        except web.HTTPRequestEntityTooLarge:
            return fc_error(413, "File or options exceeded the upload limit.", "request_too_large")
        except TimeoutError:
            return fc_error(408, "Upload exceeded the timeout.", "timeout")
        except (ValueError, AssertionError):
            return fc_error(400, "Malformed upload or options JSON.", "invalid_request")
        return await _document(body, name, kind, options)

    async def parse_for(_account, payload):
        try:
            encoded = payload["fileBase64"]
            if len(encoded) > 4 * ((MCP_MAX_FILE + 2) // 3):
                return fc_error(413, "MCP file limit is 32 KB. Use the REST upload route for larger files.", "request_too_large")
            body = base64.b64decode(encoded, validate=True)
        except (KeyError, TypeError, ValueError, binascii.Error):
            return fc_error(400, "fileBase64 must be valid base64.", "invalid_request")
        if len(body) > MCP_MAX_FILE:
            return fc_error(413, "MCP file limit is 32 KB. Use the REST upload route for larger files.", "request_too_large")
        return await _document(body, payload["filename"], payload.get("contentType") or "application/octet-stream", payload.get("options", {}))

    async def formats(_request):
        ocr_available = shutil.which("tesseract") is not None
        rows = [{"format": key, "kind": "image" if key in IMAGES else "document",
                 "extensions": ["." + ext for ext in EXTENSIONS.get(key, (key,))], "mimeTypes": list(types),
                 "available": key in DOCUMENTS or ocr_available} for key, types in (DOCUMENTS | IMAGES).items()]
        return web.json_response({"success": True, "data": {"formats": rows}})

    app.router.add_post("/v1/parse", handle)
    app.router.add_post("/v2/parse", handle)
    app.router.add_get("/v2/parse/formats", formats)
    return {"/fc/parse": parse_for}
