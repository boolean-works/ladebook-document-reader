"""Every sample is read and compared with the values the generator printed on it (samples/cast.py)."""

import io

import pytest
from cast import CARRIERS, FACTOR, LOADS, PARTIES
from reportlab.pdfgen.canvas import Canvas

from app.extract import REVIEW_BELOW, extract_pdf, find_label
from app.pdftext import PdfProblem, has_text, lines, read_pdf
from app.samples import DIR


def read(name: str):
    return extract_pdf("t", name, read_pdf((DIR / name).read_bytes()))


def values(doc) -> dict:
    return {f.key: f.value for f in doc.fields}


def iso(us: str) -> str:
    m, d, y = us.split("/")
    return f"{y}-{m}-{d}"


@pytest.mark.parametrize("ld", LOADS, ids=lambda ld: ld["load"])
def test_rate_confirmation(ld: dict) -> None:
    doc = read(f"rc-{ld['load'][4:]}.pdf")
    assert (doc.doc_type, doc.path, doc.template) == ("rate_confirmation", "templates", "Sweetgum rate confirmation")
    v = values(doc)
    car, shp, con = CARRIERS[ld["carrier"]], PARTIES[ld["shipper"]], PARTIES[ld["consignee"]]
    assert v["load_number"] == ld["load"]
    assert v["carrier_name"] == car["name"] and v["carrier_mc"] == car["mc"]
    assert (v["pickup_name"], v["pickup_city"], v["pickup_date"]) == (shp["name"], shp["city"], iso(ld["pickup"][0]))
    assert (v["delivery_name"], v["delivery_city"], v["delivery_date"]) == (con["name"], con["city"], iso(ld["delivery"][0]))
    assert v["linehaul"] == f"{ld['linehaul']:.2f}" and v["fuel_surcharge"] == f"{ld['fuel']:.2f}"
    assert v["total_rate"] == f"{ld['linehaul'] + ld['fuel']:.2f}"
    assert v["pieces"] == str(ld["pieces"]) and v["weight_lbs"] == str(ld["weight"])
    assert "approval number shown on the invoice" in v["detention_terms"]
    assert all(f.confidence >= REVIEW_BELOW and f.box for f in doc.fields if f.value is not None)


@pytest.mark.parametrize("ld", LOADS, ids=lambda ld: ld["load"])
def test_bill_of_lading(ld: dict) -> None:
    doc = read(f"bol-{ld['load'][4:]}.pdf")
    v = values(doc)
    assert doc.path == "templates"
    assert (v["bol_number"], v["load_number"], v["ship_date"]) == (ld["bol"], ld["load"], iso(ld["ship_date"]))
    assert (v["pieces"], v["weight_lbs"], v["seal_number"]) == (str(ld["pieces"]), str(ld["weight"]), ld["seal"])
    assert v["shipper_signed"] == v["carrier_signed"] == "signed"


@pytest.mark.parametrize("ld", [ld for ld in LOADS if ld["pod"]["format"] == "pdf"], ids=lambda ld: ld["load"])
def test_proof_of_delivery(ld: dict) -> None:
    doc = read(f"pod-{ld['load'][4:]}.pdf")
    v, pod = values(doc), ld["pod"]
    assert doc.path == "templates"
    assert (v["load_number"], v["bol_number"], v["delivered_date"], v["delivered_time"]) == (
        ld["load"],
        ld["bol"],
        iso(pod["date"]),
        pod["time"],
    )
    assert (v["pieces_received"], v["exceptions"], v["receiver_name"], v["receiver_signed"]) == (
        str(pod["pieces"]),
        pod["exceptions"],
        pod["receiver"],
        "signed",
    )


@pytest.mark.parametrize("ld", [ld for ld in LOADS if ld["invoice"]["layout"] == "a"], ids=lambda ld: ld["load"])
def test_invoice_with_template(ld: dict) -> None:
    doc = read(f"inv-{ld['load'][4:]}.pdf")
    v, inv = values(doc), ld["invoice"]
    assert doc.path == "templates"
    assert (v["invoice_number"], v["load_number"], v["carrier_name"]) == (
        inv["number"],
        inv["load_as_printed"],
        CARRIERS[ld["carrier"]]["name"],
    )
    assert v["total"] == f"{sum(a for _, a in inv['lines']):.2f}"
    assert v["detention"] == ("175.00" if any(lab == "Detention" for lab, _ in inv["lines"]) else None)
    assert v["remit_to"].startswith(FACTOR["name"] if inv["remit"] == "factor" else CARRIERS[ld["carrier"]]["name"])
    assert [(li.description, li.amount) for li in doc.line_items] == [(lab, f"{a:.2f}") for lab, a in inv["lines"]]
    assert next(f for f in doc.fields if f.key == "total").reasons[-1].startswith("Equals linehaul")


def test_unknown_layout_is_read_by_labels_and_sent_to_review() -> None:
    doc = read("inv-24823.pdf")
    v = values(doc)
    assert (doc.path, doc.template) == ("labels", None)
    assert (v["invoice_number"], v["invoice_date"], v["load_number"], v["total"]) == (
        "TPC-0391",
        "2027-03-05",
        "ATL-24823",
        "1425.00",
    )
    assert (v["linehaul"], v["fuel_surcharge"], v["carrier_mc"]) == ("1280.00", "145.00", "MC 9418841")
    found = [f for f in doc.fields if f.value is not None]
    assert found and all(f.status == "needs_review" and f.confidence < REVIEW_BELOW for f in found)
    assert "No template" in doc.notice


def test_a_new_broker_layout_falls_back_to_labels() -> None:
    buf = io.BytesIO()
    c = Canvas(buf)
    for y, (label, value) in zip(
        range(760, 500, -24),
        [
            ("LOAD CONFIRMATION", ""),
            ("Load No.", "PX-55120"),
            ("Carrier", "Some Carrier LLC"),
            ("Pickup date", "4/2/27"),
            ("Delivery date", "04/03/2027"),
            ("Line haul", "$900"),
            ("Fuel", "$80.00"),
            ("Total", "$980.00"),
        ],
        strict=False,
    ):
        c.drawString(60, y, label)
        c.drawString(200, y, value)
    c.save()
    doc = extract_pdf("t", "new", read_pdf(buf.getvalue()))
    v = {f.key: f for f in doc.fields}
    assert (doc.doc_type, doc.path) == ("rate_confirmation", "labels")
    assert v["load_number"].value == "PX-55120"
    assert v["pickup_date"].value == "2027-04-02" and "Two-digit year" in v["pickup_date"].reasons[-1]
    assert v["linehaul"].value == "900.00" and v["linehaul"].confidence < v["fuel_surcharge"].confidence
    assert "Equals" in v["total_rate"].reasons[-1]


def test_a_label_inside_a_longer_label_doesnt_count() -> None:
    page = read_pdf((DIR / "rc-24811.pdf").read_bytes())[0]
    rows = lines(page)
    hits = find_label(rows, "Date", True)
    assert len(hits) == 1 and rows[hits[0][0]][hits[0][2] + 1].text == "02/26/2027"


def test_no_text_layer_and_broken_files() -> None:
    buf = io.BytesIO()
    c = Canvas(buf)
    c.rect(100, 100, 300, 300, fill=1)
    c.save()
    pages = read_pdf(buf.getvalue())
    assert not has_text(pages)
    doc = extract_pdf("t", "scan", pages, hint="proof_of_delivery")
    assert doc.path == "none" and "no text layer" in doc.notice and all(f.value is None for f in doc.fields)
    with pytest.raises(PdfProblem):
        read_pdf(b"not a pdf")
    with pytest.raises(PdfProblem):
        read_pdf(b"%PDF-1.7\n garbage")
