from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

DocType = Literal["rate_confirmation", "bill_of_lading", "proof_of_delivery", "carrier_invoice", "unknown"]
Path = Literal["templates", "labels", "claude", "none"]
Status = Literal["auto", "needs_review", "absent", "confirmed", "corrected"]


class Box(BaseModel):
    page: int
    x0: float
    top: float
    x1: float
    bottom: float


class PageSize(BaseModel):
    width: float
    height: float


class FieldOut(BaseModel):
    key: str
    label: str
    kind: str
    value: str | None = None
    raw: str | None = None
    confidence: float = 0.0
    reasons: list[str] = Field(default_factory=list)
    box: Box | None = None
    status: Status = "needs_review"
    required: bool = True


class LineItem(BaseModel):
    description: str
    amount: str
    box: Box | None = None


class ExtractedDocument(BaseModel):
    id: str
    name: str
    doc_type: DocType
    path: Path
    template: str | None = None
    text_layer: bool
    media: Literal["pdf", "image"]
    pages: list[PageSize]
    fields: list[FieldOut]
    line_items: list[LineItem] = Field(default_factory=list)
    notice: str | None = None
    sample_id: str | None = None


class Finding(BaseModel):
    id: str
    check: str
    severity: Literal["fail", "warn", "pass"]
    title: str
    detail: str
    refs: list[dict[str, str]] = Field(default_factory=list)


class LoadResult(BaseModel):
    load_number: str
    documents: dict[str, str]  # doc_type -> document id
    findings: list[Finding]
    verdict: Literal["ready", "hold", "review"]
    verdict_text: str
    agreed: str | None = None
    billed: str | None = None


class CheckRequest(BaseModel):
    documents: list[ExtractedDocument] = Field(max_length=60)


class CheckResponse(BaseModel):
    loads: list[LoadResult]
    unmatched: list[str]


class SampleInfo(BaseModel):
    id: str
    file: str
    doc_type: DocType
    load: str
    media: Literal["pdf", "image"]


class NormaliseRequest(BaseModel):
    kind: Literal["text", "date", "time", "money", "int", "load", "ref", "mc", "signature"]
    value: str = Field(max_length=500)


class NormaliseResponse(BaseModel):
    value: str | None
    ok: bool
    note: str | None = None
