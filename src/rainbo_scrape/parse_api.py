"""POST /v1/parse accepts an uploaded PDF, DOCX, or image. OCR runs only when tesseract is installed."""
import shutil

from aiohttp import web

from .parser import parse


def install(app):
    async def handle(request):
        if not request.content_type.startswith("multipart/"):
            return web.json_response({"error": "Send multipart form data with a file field.", "code": "invalid_request"}, status=400)
        field = await request.post()
        upload = field.get("file")
        if upload is None:
            return web.json_response({"error": "The form needs a file field.", "code": "invalid_request"}, status=400)
        if isinstance(upload, str):
            body, name, kind = upload.encode(), "upload.txt", "text/plain"
        elif isinstance(upload, bytes):
            body, name, kind = upload, "upload.bin", "application/octet-stream"
        else:
            body = upload.file.read() if hasattr(upload, "file") else upload.read()
            name = getattr(upload, "filename", "") or "upload"
            kind = getattr(upload, "content_type", "") or ""
        if not isinstance(body, bytes) or not body:
            return web.json_response({"error": "The file was empty.", "code": "invalid_request"}, status=400)
        if len(body) > 8_000_000:
            return web.json_response({"error": "Files must be 8 MB or smaller.", "code": "request_too_large"}, status=413)
        if kind.startswith("image/") or name.lower().endswith((".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp")):
            if shutil.which("tesseract") is None:
                return web.json_response({
                    "error": "OCR is not available on this machine. Install tesseract, then retry the image.",
                    "code": "ocr_unavailable",
                }, status=501)
            import asyncio
            proc = await asyncio.create_subprocess_exec(
                "tesseract", "stdin", "stdout", stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            out, _err = await proc.communicate(body)
            text = out.decode("utf-8", "replace").strip()
            return web.json_response({"success": True, "data": {"markdown": text, "metadata": {"source": name, "ocr": True}}})
        result = await parse(body, "https://upload.invalid/" + name, kind or "application/octet-stream")
        thin = result.get("kind") == "pdf" and len(result.get("text") or "") < 20
        note = None
        if thin and shutil.which("tesseract") is None:
            note = "This PDF has almost no text layer. OCR needs tesseract on the server."
        return web.json_response({
            "success": True,
            "data": {"markdown": result.get("markdown") or "", "metadata": {"title": result.get("title") or "", "kind": result.get("kind"), "source": name}},
            **({"warning": note} if note else {}),
        })

    app.router.add_post("/v1/parse", handle)
    app.router.add_post("/v2/parse", handle)
