"""Field kinds: how a raw string from a document becomes a clean value, and whether it had to be tidied to get there.

normalise() returns (value, ok, tidied, note):
  ok       the raw text is a valid value of this kind
  tidied   it was valid only after a fix (a two-digit year, a missing cents part); costs a little confidence
"""

from __future__ import annotations

import re
from datetime import date

KINDS = ("text", "date", "time", "money", "int", "load", "ref", "mc", "signature")

_MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def _date(raw: str) -> tuple[str | None, bool, str]:
    s = raw.strip().rstrip(".,")
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})", s)
    if m:
        mo, d, y = int(m[1]), int(m[2]), int(m[3])
        tidied = len(m[3]) == 2
        if tidied:
            y += 2000
        try:
            return date(y, mo, d).isoformat(), tidied, "Two-digit year read as 20xx" if tidied else ""
        except ValueError:
            return None, False, f'"{raw}" isn\'t a real date'
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3])).isoformat(), False, ""
        except ValueError:
            return None, False, f'"{raw}" isn\'t a real date'
    m = re.fullmatch(r"([A-Za-z]{3})[a-z]*\.? (\d{1,2}),? (\d{4})", s)
    if m and m[1].lower() in _MONTHS:
        try:
            return date(int(m[3]), _MONTHS[m[1].lower()], int(m[2])).isoformat(), True, "Written-out date converted"
        except ValueError:
            return None, False, f'"{raw}" isn\'t a real date'
    return None, False, f'"{raw}" isn\'t a date'


def _money(raw: str) -> tuple[str | None, bool, str]:
    s = raw.strip().replace(" ", "")
    m = re.fullmatch(r"(-)?\$?(\d{1,3}(?:,\d{3})*|\d+)(\.\d{2})?(?:USD)?", s)
    if not m:
        return None, False, f'"{raw}" isn\'t an amount'
    whole = m[2].replace(",", "")
    cents = m[3] or ".00"
    tidied = not s.lstrip("-").startswith("$") or not m[3]
    value = f"{'-' if m[1] else ''}{int(whole)}{cents}"
    return value, tidied, "Amount written without a $ sign or cents" if tidied else ""


def normalise(kind: str, raw: str | None) -> tuple[str | None, bool, bool, str]:
    if raw is None or not raw.strip() or re.fullmatch(r"_+", raw.strip()):
        return None, False, False, "Not found"
    s = re.sub(r"\s+", " ", raw.strip())
    if kind == "text":
        return s, True, False, ""
    if kind == "date":
        v, tidied, note = _date(s)
        return v, v is not None, tidied, note
    if kind == "time":
        m = re.fullmatch(r"(\d{1,2}):(\d{2})(?:\s?([AaPp])\.?[Mm]\.?)?", s)
        if not m or int(m[2]) > 59:
            return None, False, False, f'"{raw}" isn\'t a time'
        h = int(m[1]) % 12 + (12 if m[3] and m[3].lower() == "p" else 0) if m[3] else int(m[1])
        return (f"{h:02d}:{m[2]}", h < 24, bool(m[3]), "12-hour time converted" if m[3] else "")
    if kind == "money":
        v, tidied, note = _money(s)
        return v, v is not None, tidied, note
    if kind == "int":
        m = re.fullmatch(r"(\d{1,3}(?:,\d{3})*|\d+)(?:\s+(?:pallets?|pcs|pieces|skids|units|lbs?))?", s, re.I)
        if not m:
            return None, False, False, f'"{raw}" isn\'t a whole number'
        return str(int(m[1].replace(",", ""))), True, False, ""
    if kind == "load":
        u = s.upper().replace(" ", "")
        if re.fullmatch(r"[A-Z]{2,4}-?\d{4,7}", u):
            return u, True, False, ""
        return None, False, False, f'"{raw}" doesn\'t look like a load number'
    if kind == "ref":
        u = s.upper()
        if re.fullmatch(r"[A-Z0-9][A-Z0-9-]{2,24}", u):
            return u, True, False, ""
        return None, False, False, f'"{raw}" doesn\'t look like a reference number'
    if kind == "mc":
        m = re.search(r"(?:MC[ #-]*)?(\d{5,8})\b", s, re.I)
        if not m:
            return None, False, False, f'"{raw}" isn\'t an MC number'
        return f"MC {m[1]}", True, not re.match(r"MC", s, re.I), "MC prefix added" if not re.match(r"MC", s, re.I) else ""
    if kind == "signature":
        if re.search(r"signed electronically by\s+\S", s, re.I):
            return "signed", True, False, ""
        return "not signed", True, False, "No signature text"
    raise ValueError(f"unknown kind {kind}")


def as_cents(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        neg = value.startswith("-")
        whole, _, frac = value.lstrip("-").partition(".")
        cents = int(whole) * 100 + int((frac + "00")[:2])
        return -cents if neg else cents
    except ValueError:
        return None


def dollars(cents: int | None) -> str:
    return "—" if cents is None else f"${cents / 100:,.2f}"
