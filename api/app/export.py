"""Exports: CSV for any spreadsheet, and a Google Sheets adapter that appends the loads to a sheet.

The Sheets adapter is off unless GOOGLE_SERVICE_ACCOUNT_JSON and LADEBOOK_SHEET_ID are set, and the route that uses it
also needs LADEBOOK_ADMIN_TOKEN. It writes with the service account's own access to that one sheet (the sheet must be
shared with the service account's email). Unverified: not run against a live Google account.
"""

from __future__ import annotations

import csv
import io
import json
import os

import httpx

from .models import CheckResponse, ExtractedDocument

SHEETS_SCOPE = "https://www.googleapis.com/auth/spreadsheets"
LOAD_HEADERS = [
    "Load #",
    "Carrier",
    "Carrier MC #",
    "Pickup date",
    "Delivery date",
    "Agreed",
    "Billed",
    "POD signed",
    "Pallets shipped",
    "Pallets received",
    "Verdict",
    "Problems",
    "Warnings",
]


def _v(doc: ExtractedDocument | None, key: str) -> str:
    if not doc:
        return ""
    f = next((f for f in doc.fields if f.key == key), None)
    return f.value or "" if f else ""


def load_rows(docs: list[ExtractedDocument], result: CheckResponse) -> list[list[str]]:
    by_id = {d.id: d for d in docs}
    rows = []
    for ld in result.loads:
        g = {t: by_id.get(i) for t, i in ld.documents.items()}
        rc, bol, pod = g.get("rate_confirmation"), g.get("bill_of_lading"), g.get("proof_of_delivery")
        rows.append(
            [
                ld.load_number,
                _v(rc, "carrier_name"),
                _v(rc, "carrier_mc"),
                _v(rc, "pickup_date"),
                _v(rc, "delivery_date"),
                ld.agreed or "",
                ld.billed or "",
                _v(pod, "receiver_signed"),
                _v(bol, "pieces"),
                _v(pod, "pieces_received"),
                ld.verdict_text,
                " | ".join(f.title for f in ld.findings if f.severity == "fail"),
                " | ".join(f.title for f in ld.findings if f.severity == "warn"),
            ]
        )
    return rows


def field_rows(docs: list[ExtractedDocument]) -> list[list[str]]:
    rows = []
    for d in docs:
        load = _v(d, "load_number")
        for f in d.fields:
            if f.status == "absent":
                continue
            rows.append([d.name, d.doc_type, load, f.label, f.value or "", f"{f.confidence:.2f}", f.status, d.path])
    return rows


def to_csv(headers: list[str], rows: list[list[str]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(headers)
    for r in rows:
        # A leading =, +, - or @ would run as a formula when the file is opened in a spreadsheet.
        w.writerow([f"'{c}" if c[:1] in ("=", "+", "-", "@") and not c[1:2].isdigit() else c for c in r])
    return buf.getvalue()


def sheets_enabled() -> bool:
    return bool(os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON") and os.environ.get("LADEBOOK_SHEET_ID"))


def append_to_sheet(rows: list[list[str]]) -> dict:
    """spreadsheets.values.append with USER_ENTERED, one row per load, under the header row."""
    from google.oauth2 import service_account  # imported here so the API starts without it configured

    info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    creds = service_account.Credentials.from_service_account_info(info, scopes=[SHEETS_SCOPE])
    token = _token(creds)
    sheet = os.environ["LADEBOOK_SHEET_ID"]
    tab = os.environ.get("LADEBOOK_SHEET_TAB", "Loads")
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{sheet}/values/{tab}!A1:append"
    r = httpx.post(
        url,
        params={"valueInputOption": "USER_ENTERED", "insertDataOption": "INSERT_ROWS"},
        headers={"Authorization": f"Bearer {token}"},
        json={"values": rows},
        timeout=20,
    )
    r.raise_for_status()
    body = r.json()
    return {"updated_range": body.get("updates", {}).get("updatedRange"), "rows": len(rows)}


def _token(creds) -> str:
    """Exchange the service account's signed JWT for an access token (RFC 7523 bearer grant)."""
    import time

    from google.auth import jwt as gjwt

    now = int(time.time())
    assertion = gjwt.encode(
        creds.signer,
        {
            "iss": creds.service_account_email,
            "scope": SHEETS_SCOPE,
            "aud": "https://oauth2.googleapis.com/token",
            "iat": now,
            "exp": now + 600,
        },
    )
    r = httpx.post(
        "https://oauth2.googleapis.com/token",
        data={
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": assertion.decode() if isinstance(assertion, bytes) else assertion,
        },
        timeout=20,
    )
    r.raise_for_status()
    return r.json()["access_token"]
