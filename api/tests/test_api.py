import io

from reportlab.pdfgen.canvas import Canvas

from app.samples import DIR


def test_health_and_samples(client) -> None:
    h = client.get("/health").json()
    assert h == {"status": "ok", "claude": False, "sheets": False, "templates": 4, "samples": 16}
    s = client.get("/samples").json()
    assert len(s) == 16 and {x["doc_type"] for x in s} == {
        "rate_confirmation",
        "bill_of_lading",
        "proof_of_delivery",
        "carrier_invoice",
    }
    r = client.get("/samples/rc-24811.pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    assert client.get("/samples/pod-24829.jpg").headers["content-type"] == "image/jpeg"
    assert client.get("/samples/../app/main.py").status_code == 404
    assert client.get("/samples/nothing.pdf").status_code == 404


def test_upload_is_read_and_not_kept(client) -> None:
    data = (DIR / "inv-24817.pdf").read_bytes()
    r = client.post("/extract", files={"file": ("my invoice.pdf", data, "application/pdf")})
    d = r.json()
    assert r.status_code == 200 and d["name"] == "my invoice" and d["path"] == "templates" and d["doc_type"] == "carrier_invoice"
    assert d["id"].startswith("doc-") and d["pages"] == [{"width": 612.0, "height": 792.0}]


def test_photo_upload_says_why_it_cant_be_read(client) -> None:
    data = (DIR / "pod-24829.jpg").read_bytes()
    d = client.post("/extract", files={"file": ("pod.jpg", data, "image/jpeg")}, data={"doc_type": "proof_of_delivery"}).json()
    assert d["path"] == "none" and d["media"] == "image" and d["pages"] == [{"width": 1000.0, "height": 1240.0}]
    assert "switched off" in d["notice"] and all(f["value"] is None for f in d["fields"])


def test_rejects_wrong_type_big_files_and_broken_pdfs(client) -> None:
    assert client.post("/extract", files={"file": ("a.txt", b"hello", "text/plain")}).status_code == 415
    big = b"%PDF-1.7\n" + b"0" * (4 * 1024 * 1024 + 10)
    assert client.post("/extract", files={"file": ("big.pdf", big, "application/pdf")}).status_code == 413
    assert client.post("/extract", files={"file": ("bad.pdf", b"%PDF-1.7\nnope", "application/pdf")}).status_code == 422


def test_scan_without_text(client) -> None:
    buf = io.BytesIO()
    c = Canvas(buf)
    c.rect(50, 50, 400, 600, fill=1)
    c.save()
    d = client.post(
        "/extract", files={"file": ("scan.pdf", buf.getvalue(), "application/pdf")}, data={"doc_type": "bill_of_lading"}
    ).json()
    assert d["path"] == "none" and d["doc_type"] == "bill_of_lading" and "scan" in d["notice"]


def test_check_and_csv_export(client) -> None:
    docs = [client.post(f"/extract/sample/{s['id']}").json() for s in client.get("/samples").json()]
    r = client.post("/check", json={"documents": docs}).json()
    assert [(ld["load_number"], ld["verdict"]) for ld in r["loads"]] == [
        ("ATL-24811", "ready"),
        ("ATL-24817", "hold"),
        ("ATL-24823", "hold"),
        ("ATL-24829", "review"),
    ]
    csv = client.post("/export/csv", json={"documents": docs}).text
    assert csv.splitlines()[0].startswith("Load #,Carrier") and len(csv.splitlines()) == 5
    assert "$175.00 over the agreed rate" in csv
    fields = client.post("/export/csv?kind=fields", json={"documents": docs}).text
    assert "Confidence" in fields.splitlines()[0] and "TPC-0391,0.85,needs_review,labels" in fields


def test_csv_cells_cant_run_as_formulas(client) -> None:
    from app.export import to_csv

    out = to_csv(["a"], [['=HYPERLINK("x")'], ["-5.00"], ["@SUM(A1)"]])
    assert "'=HYPERLINK" in out and "\r\n-5.00\r\n" in out and "'@SUM" in out


def test_sheets_is_off_and_guarded(client, monkeypatch) -> None:
    assert client.post("/export/sheets", json={"documents": []}).status_code == 503
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON", "{}")
    monkeypatch.setenv("LADEBOOK_SHEET_ID", "x")
    monkeypatch.setenv("LADEBOOK_ADMIN_TOKEN", "secret-token")
    assert client.post("/export/sheets", json={"documents": []}).status_code == 401
    assert client.post("/export/sheets", json={"documents": []}, headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_rate_limit(client) -> None:
    from app import limits

    for _ in range(60):
        limits.take("export:unknown", 60, 3600)
    assert client.post("/export/csv", json={"documents": []}).status_code == 429


def test_normalise_typed_values(client) -> None:
    def n(kind, value):
        return client.post("/fields/normalise", json={"kind": kind, "value": value}).json()

    assert n("money", "$1,765") == {"value": "1765.00", "ok": True, "note": n("money", "$1,765")["note"]}
    assert n("date", "3/4/27")["value"] == "2027-03-04"
    assert n("date", "next tuesday")["ok"] is False
    assert n("signature", "signed")["value"] == "signed"
    assert client.post("/fields/normalise", json={"kind": "sql", "value": "x"}).status_code == 422
