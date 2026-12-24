"""Ladebook's API. Stateless: an uploaded file is read and handed back as fields; nothing a visitor uploads is stored."""

from __future__ import annotations

import hmac
import os
import re
import uuid
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response

from . import claude
from .checks import check
from .export import LOAD_HEADERS, append_to_sheet, field_rows, load_rows, sheets_enabled, to_csv
from .extract import empty, extract_pdf
from .fields import normalise
from .images import sniff
from .limits import client_ip, take
from .models import CheckRequest, CheckResponse, ExtractedDocument, NormaliseRequest, NormaliseResponse, PageSize, SampleInfo
from .pdftext import PdfProblem, read_pdf
from .samples import DIR, sample, sample_bytes, samples
from .schema import DOC_TYPES
from .templates import TEMPLATES

MAX_UPLOAD_BYTES = 4 * 1024 * 1024  # Vercel's request body limit is 4.5 MB
CLAUDE_PER_DAY = 20

app = FastAPI(title="Ladebook API", version="1.0.0", docs_url="/docs", redoc_url=None)


def _ip(request: Request) -> str:
    return client_ip(request.headers.get("x-forwarded-for"), request.headers.get("x-real-ip"))


def _limit(request: Request, bucket: str, limit: int, window_s: float) -> None:
    if not take(f"{bucket}:{_ip(request)}", limit, window_s):
        raise HTTPException(429, "Too many requests from your connection. Try again in a few minutes.")


@app.get("/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "claude": claude.enabled(),
        "sheets": sheets_enabled(),
        "templates": len(TEMPLATES),
        "samples": len(samples()),
    }


@app.get("/samples", response_model=list[SampleInfo])
def list_samples() -> list[SampleInfo]:
    return samples()


@app.get("/samples/{file}")
def sample_file(file: str) -> FileResponse:
    s = next((s for s in samples() if s.file == file), None)
    if not s:
        raise HTTPException(404, "No such sample.")
    return FileResponse(
        DIR / s.file,
        media_type="image/jpeg" if s.media == "image" else "application/pdf",
        headers={"Cache-Control": "public, max-age=86400"},
    )


def _read(request: Request, data: bytes, name: str, hint: str | None, path: str, sample_id: str | None) -> ExtractedDocument:
    hint = hint if hint in DOC_TYPES else None
    img = sniff(data)
    want_claude = path in ("auto", "claude") and claude.enabled()
    # Model reads cost money, so they get a daily allowance per connection; past it, templates only.
    use_claude = want_claude and take(f"claude:{_ip(request)}", CLAUDE_PER_DAY, 86400)
    doc_id = f"doc-{uuid.uuid4().hex[:10]}"
    if img:
        media_type, w, h = img
        sizes = [PageSize(width=w, height=h)]
        if use_claude:
            got = claude.read(data, media_type, name, [], sizes, hint, sample_id)
            if got:
                return got
        why = (
            "Claude was unavailable just now"
            if use_claude
            else "the Claude path is switched off here"
            if not claude.enabled()
            else ("today's Claude reads for your connection are used up")
        )
        return empty(
            doc_id,
            name,
            hint,
            "image",
            sizes,
            sample_id,
            f"This is a photo, so it has no text layer for the templates to read, and {why}. Type the values in from the image.",
        )
    try:
        pages = read_pdf(data)
    except PdfProblem as e:
        raise HTTPException(422, str(e)) from e
    if use_claude and path == "claude":
        got = claude.read(
            data, "application/pdf", name, pages, [PageSize(width=p.width, height=p.height) for p in pages], hint, sample_id
        )
        if got:
            return got
    doc = extract_pdf(doc_id, name, pages, hint, sample_id)
    if doc.path == "none" and use_claude:
        got = claude.read(data, "application/pdf", name, pages, doc.pages, hint, sample_id)
        if got:
            return got
    return doc


@app.post("/extract", response_model=ExtractedDocument)
async def extract(
    request: Request,
    file: Annotated[UploadFile, File()],
    doc_type: Annotated[str | None, Form()] = None,
    path: Annotated[str, Form()] = "auto",
) -> ExtractedDocument:
    """Read an uploaded PDF or photo. The file isn't kept."""
    _limit(request, "extract", 120, 3600)
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "That file is over 4 MB. Compress it or split it, and try again.")
    if not data.startswith(b"%PDF") and not sniff(data):
        raise HTTPException(415, "Upload a PDF, JPEG or PNG.")
    name = re.sub(r"\.(pdf|jpe?g|png)$", "", file.filename or "Document", flags=re.I).strip()[:120] or "Document"
    return _read(request, data, name, doc_type, path, None)


@app.post("/extract/sample/{sample_id}", response_model=ExtractedDocument)
def extract_sample(request: Request, sample_id: str, path: str = "auto") -> ExtractedDocument:
    _limit(request, "extract-sample", 2000, 3600)  # server-side sample files, no model calls
    s = sample(sample_id)
    if not s:
        raise HTTPException(404, "No such sample.")
    doc = _read(request, sample_bytes(s), s.file, s.doc_type, path, s.id)
    return doc.model_copy(update={"id": s.id})


@app.post("/fields/normalise", response_model=NormaliseResponse)
def normalise_value(request: Request, body: NormaliseRequest) -> NormaliseResponse:
    """Tidy a value a person typed in review, with the same rules the readers use."""
    _limit(request, "normalise", 600, 3600)
    typed = body.value.strip().lower()
    if body.kind == "signature" and typed in ("signed", "not signed"):  # the review screen offers exactly these two
        return NormaliseResponse(value=typed, ok=True)
    value, ok, _tidied, note = normalise(body.kind, body.value)
    return NormaliseResponse(value=value, ok=ok and value is not None, note=note)


@app.post("/check", response_model=CheckResponse)
def run_checks(request: Request, body: CheckRequest) -> CheckResponse:
    _limit(request, "check", 600, 3600)
    return check(body.documents)


@app.post("/export/csv")
def export_csv(request: Request, body: CheckRequest, kind: str = "loads") -> Response:
    _limit(request, "export", 60, 3600)
    if kind == "fields":
        text = to_csv(
            ["Document", "Type", "Load #", "Field", "Value", "Confidence", "Status", "Read by"], field_rows(body.documents)
        )
    else:
        text = to_csv(LOAD_HEADERS, load_rows(body.documents, check(body.documents)))
    return Response(
        text, media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="ladebook-{kind}.csv"'}
    )


@app.post("/export/sheets")
def export_sheets(request: Request, body: CheckRequest) -> dict:
    _limit(request, "sheets", 10, 3600)
    if not sheets_enabled():
        raise HTTPException(503, "The Google Sheets adapter is switched off.")
    want = os.environ.get("LADEBOOK_ADMIN_TOKEN", "")
    got = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    if not want or not hmac.compare_digest(got, want):
        raise HTTPException(401, "Admin token required.")
    try:
        return append_to_sheet(load_rows(body.documents, check(body.documents)))
    except Exception as e:  # noqa: BLE001  (report the adapter failure, never the credentials)
        raise HTTPException(502, f"Google Sheets refused the append: {type(e).__name__}") from e
