"""Read a document into typed fields, each with a confidence score, the reasons for it, and where it is on the page.

Two paths without AI, always labelled on the result:
  templates  the layout matched a known template; each field is read from its exact place next to its label.
  labels     no template matched; fields are found by common label wordings only, at lower confidence, so they
             go to review.
A file with no text layer (a photo, a scan) can't be read without the Claude path; its fields come back empty for
a person to fill in, and the notice says why.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .fields import as_cents, normalise
from .models import Box, ExtractedDocument, FieldOut, LineItem, PageSize
from .pdftext import Page, Word, full_text, has_text, lines
from .schema import SCHEMAS, Spec, guess_type
from .templates import Loc, Template, match

REVIEW_BELOW = 0.90
CAP = 0.98
GAP = 18.0  # points between words that ends a value
# An amount on a document: a $ sign, or cents, or both. Bare numbers (ZIP codes, MC numbers) aren't amounts.
_MONEY = re.compile(r"^-?\$\d{1,3}(,\d{3})*(\.\d{2})?$|^-?\$\d+(\.\d{2})?$|^-?\d{1,3}(,\d{3})*\.\d{2}$|^-?\d+\.\d{2}$")
KIND_NAMES = {
    "date": "date",
    "time": "time",
    "money": "amount",
    "int": "number",
    "load": "load number",
    "ref": "reference",
    "mc": "MC number",
    "text": "text",
    "signature": "signature",
}


@dataclass
class Hit:
    words: list[Word]
    raw: str


def _norm_token(s: str) -> str:
    return s.rstrip(":").strip()


def find_label(rows: list[list[Word]], label: str, exact_case: bool) -> list[tuple[int, int, int]]:
    """Every place the label's words appear in sequence, as (row, first word, last word). The label must stand on its
    own: a word just before it on the same line means it's part of a longer label ("Pickup date" is not "Date")."""
    want = label.split()
    eq = (lambda a, b: a == b) if exact_case else (lambda a, b: a.lower() == b.lower())
    out = []
    for r, row in enumerate(rows):
        for i in range(len(row) - len(want) + 1):
            if all(eq(_norm_token(row[i + k].text), want[k]) for k in range(len(want))):
                if i > 0 and row[i].x0 - row[i - 1].x1 < 10:
                    continue
                last = row[i + len(want) - 1]
                if i + len(want) < len(row) and row[i + len(want)].x0 - last.x1 < 1:
                    continue
                out.append((r, i, i + len(want) - 1))
    return out


def _chunks(words: list[Word]) -> list[list[Word]]:
    out: list[list[Word]] = []
    for w in words:
        if out and w.x0 - out[-1][-1].x1 <= GAP:
            out[-1].append(w)
        else:
            out.append([w])
    return out


def _join(words: list[Word]) -> str:
    return " ".join(w.text for w in words)


def locate(page: Page, rows: list[list[Word]], loc: Loc, label: str, exact_case: bool) -> Hit | None:
    if loc.how == "first_line":
        first = _chunks(rows[0])[0] if rows else []
        return Hit(first, _join(first)) if first else None
    if loc.how == "search":
        for row in rows[:8]:
            m = re.search(loc.pattern or "", _join(row))
            if m:
                ws = [w for w in row if w.text in m[0].split()]
                return Hit(ws or row, m[0])
        return None
    for r, i, j in find_label(rows, label, exact_case):
        row, first, last = rows[r], rows[r][i], rows[r][j]
        if loc.how == "right":
            right = [w for w in row[j + 1 :] if w.x0 > last.x1]
            if not right or right[0].x0 - last.x1 > 140:
                continue
            value = _chunks(right)[0]
            if loc.wrap:
                for nxt in rows[r + 1 : r + 4]:
                    cont = [w for w in nxt if abs(w.x0 - value[0].x0) < 3]
                    if not cont or any(w.x1 < value[0].x0 - 2 for w in nxt) or nxt[0].mid - value[-1].mid > 18:
                        break
                    value = value + _chunks([w for w in nxt if w.x0 >= value[0].x0 - 3])[0]
            return Hit(value, _join(value))
        if loc.how == "row_amount":
            amounts = [w for w in row[j + 1 :] if _MONEY.match(w.text)]
            if amounts:
                return Hit([amounts[-1]], amounts[-1].text)
            continue
        if loc.how == "below":
            below = [row2 for row2 in rows[r + 1 :] if row2[0].top > last.bottom][: loc.line + 2]
            seen = 0
            for row2 in below:
                near = [w for w in row2 if w.x0 >= first.x0 - 14]
                if not near or abs(near[0].x0 - first.x0) > 14:
                    continue
                seen += 1
                if seen == loc.line:
                    value = _chunks(near)[0]
                    return Hit(value, _join(value))
            continue
        if loc.how == "above":
            above = [row2 for row2 in rows[:r] if 0 < first.top - row2[-1].bottom < 30]
            if not above:
                return Hit([first], "")
            ws = [w for w in above[-1] if w.x0 >= first.x0 - 5 and w.x0 < first.x0 + 520]
            return Hit(ws, _join(ws)) if ws else Hit([first], "")
    return None


def _box(words: list[Word]) -> Box | None:
    if not words:
        return None
    return Box(
        page=words[0].page,
        x0=min(w.x0 for w in words),
        top=min(w.top for w in words),
        x1=max(w.x1 for w in words),
        bottom=max(w.bottom for w in words),
    )


def _field(spec: Spec, hit: Hit | None, conf: float, reasons: list[str], pattern: str | None = None) -> FieldOut:
    raw = hit.raw if hit else None
    if hit and pattern:
        m = re.search(pattern, raw or "")
        raw = m[0] if m else None
    if hit is None or raw is None:
        if spec.optional:
            return FieldOut(
                key=spec.key,
                label=spec.label,
                kind=spec.kind,
                confidence=1.0,
                reasons=["Not on this document"],
                status="absent",
                required=False,
            )
        status = "needs_review" if spec.required else "absent"
        return FieldOut(
            key=spec.key,
            label=spec.label,
            kind=spec.kind,
            confidence=0.0,
            reasons=["Not found"],
            status=status,
            required=spec.required,
        )
    value, ok, tidied, note = normalise(spec.kind, raw)
    if spec.kind == "signature" and raw == "":
        reasons = [*reasons, "Signature line is blank"]
    elif not ok:
        conf *= 0.3
        reasons = [*reasons, note]
    elif tidied:
        conf *= 0.9
        reasons = [*reasons, note]
    else:
        reasons = [*reasons, f"Valid {KIND_NAMES[spec.kind]}"]
    conf = round(min(conf, CAP), 2)
    status = "auto" if conf >= REVIEW_BELOW and value is not None else "needs_review"
    return FieldOut(
        key=spec.key,
        label=spec.label,
        kind=spec.kind,
        value=value,
        raw=raw,
        confidence=conf,
        reasons=reasons,
        box=_box(hit.words),
        status=status,
        required=spec.required,
    )


def by_template(page: Page, t: Template) -> list[FieldOut]:
    rows = lines(page)
    out = []
    for spec in SCHEMAS[t.doc_type]:
        loc = t.fields.get(spec.key)
        hit = locate(page, rows, loc, loc.label, True) if loc else None
        out.append(_field(spec, hit, 1.0, [f"Read from its place on the {t.name} template"], loc.pattern if loc else None))
    return out


def by_labels(page: Page, doc_type: str) -> list[FieldOut]:
    """No template: try every known wording of each label, to the right and below. Disagreeing candidates cost more."""
    rows = lines(page)
    out = []
    for spec in SCHEMAS[doc_type]:
        if spec.key == "carrier_name" and doc_type == "carrier_invoice":
            hit = locate(page, rows, Loc("first_line"), "", False)
            f = _field(spec, hit, 0.7, ["Taken from the top of the page: no label, no template"])
            out.append(f)
            continue
        # Labels sit beside their values or above them. Take the first placement that gives a valid value; keep the
        # first invalid one only as a last resort, so a person sees what was there.
        valid: list[Hit] = []
        fallback: Hit | None = None
        for alias in spec.aliases:
            hows = ("row_amount", "right", "below") if spec.kind == "money" else ("right", "below")
            for how in hows:
                h = locate(page, rows, Loc(how, alias), alias, False)
                if not h or not h.raw:
                    continue
                if normalise(spec.kind, h.raw)[1]:
                    valid.append(h)
                    break
                fallback = fallback or h
            if valid:
                break
        hit = valid[0] if valid else fallback
        out.append(
            _field(spec, hit, 0.85, ["Found by its label only: no template for this layout"])
            if hit
            else _field(spec, None, 0.0, [])
        )
    return out


def invoice_lines(page: Page) -> list[LineItem]:
    out = []
    for row in lines(page):
        if not row or not _MONEY.match(row[-1].text) or len(row) < 2:
            continue
        desc = _chunks(row[:-1])[0]
        text = _join(desc)
        if re.search(r"total|amount due|balance", text, re.I):
            continue
        out.append(
            LineItem(description=text, amount=normalise("money", row[-1].text)[0] or row[-1].text, box=_box(desc + [row[-1]]))
        )
    return out


def consistency(doc_type: str, fields: list[FieldOut]) -> None:
    """Totals that should add up, checked inside the one document."""
    f = {x.key: x for x in fields}
    if doc_type == "rate_confirmation":
        parts, total = ["linehaul", "fuel_surcharge"], f.get("total_rate")
    elif doc_type == "carrier_invoice":
        parts, total = ["linehaul", "fuel_surcharge", "detention", "lumper"], f.get("total")
    else:
        return
    if not total or total.value is None or f["linehaul"].value is None:
        return
    s = sum(as_cents(f[k].value) or 0 for k in parts if k in f)
    names = " + ".join(f[k].label.lower() for k in parts if k in f and f[k].value is not None)
    if s == as_cents(total.value):
        total.reasons.append(f"Equals {names}")
    else:
        total.confidence = round(total.confidence * 0.7, 2)
        total.reasons.append(f"Doesn't equal {names}")
        total.status = "needs_review"


def extract_pdf(
    doc_id: str, name: str, pages: list[Page], hint: str | None = None, sample_id: str | None = None
) -> ExtractedDocument:
    sizes = [PageSize(width=p.width, height=p.height) for p in pages]
    if not has_text(pages):
        return empty(
            doc_id,
            name,
            hint,
            "pdf",
            sizes,
            sample_id,
            "This PDF has no text layer (it's a scan). The template path needs text to read, so type the values in, "
            "or switch on the Claude path, which reads scans.",
        )
    text = full_text(pages)
    t = match(text)
    doc_type = t.doc_type if t else (guess_type(text) or hint)
    if not doc_type:
        return empty(
            doc_id,
            name,
            None,
            "pdf",
            sizes,
            sample_id,
            "Ladebook couldn't tell what kind of document this is. Choose its type to fill it in.",
        )
    page = pages[0]
    fields = by_template(page, t) if t else by_labels(page, doc_type)
    consistency(doc_type, fields)
    items = invoice_lines(page) if doc_type == "carrier_invoice" else []
    notice = None if t else "No template matches this layout, so fields were found by their labels only and need a check."
    return ExtractedDocument(
        id=doc_id,
        name=name,
        doc_type=doc_type,
        path="templates" if t else "labels",
        template=t.name if t else None,
        text_layer=True,
        media="pdf",
        pages=sizes,
        fields=fields,
        line_items=items,
        notice=notice,
        sample_id=sample_id,
    )


def empty(
    doc_id: str, name: str, doc_type: str | None, media: str, sizes: list[PageSize], sample_id: str | None, notice: str
) -> ExtractedDocument:
    fields = []
    if doc_type:
        for spec in SCHEMAS[doc_type]:
            fields.append(
                FieldOut(
                    key=spec.key,
                    label=spec.label,
                    kind=spec.kind,
                    confidence=0.0,
                    reasons=["Not read: no text layer"],
                    status="needs_review" if spec.required else "absent",
                    required=spec.required,
                )
            )
    return ExtractedDocument(
        id=doc_id,
        name=name,
        doc_type=doc_type or "unknown",
        path="none",
        text_layer=False,
        media=media,
        pages=sizes,
        fields=fields,
        notice=notice,
        sample_id=sample_id,
    )
