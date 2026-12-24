"""Generates the sample paperwork in this folder. Run from api/:  uv run python samples/generate.py

Each document type has its own layout, as it would coming from different companies' systems. Carrier invoice
layout "b" deliberately has no template in Ladebook, to show the label-only path. The proof of delivery for
ATL-24829 is drawn as a phone photo of a paper form, with no text layer at all.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.colors import Color, HexColor
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen.canvas import Canvas

sys.path.insert(0, str(Path(__file__).parent))
from cast import BROKER, CARRIERS, DETENTION_TERMS, FACTOR, LOADS, PARTIES, money, sample_files  # noqa: E402

OUT = Path(__file__).parent
W, H = LETTER
INK = HexColor("#1b2430")
GREY = HexColor("#5b6573")
RULE = HexColor("#c9ced6")
SAMPLE_NOTE = "SAMPLE DOCUMENT - fictional businesses, generated for the Ladebook demo"


def canvas(path: Path, title: str) -> Canvas:
    c = Canvas(str(path), pagesize=LETTER, pageCompression=1)
    c.setTitle(title)
    c.setAuthor("Ladebook sample generator")
    c.setCreator("Ladebook sample generator")
    c.setProducer("Ladebook sample generator")
    return c


def text(
    c: Canvas, x: float, y: float, s: str, size: float = 10, bold: bool = False, color: Color = INK, font: str | None = None
):
    c.setFillColor(color)
    c.setFont(font or ("Helvetica-Bold" if bold else "Helvetica"), size)
    c.drawString(x, y, s)


def rtext(c: Canvas, x: float, y: float, s: str, size: float = 10, bold: bool = False):
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    c.drawRightString(x, y, s)


def pair(c: Canvas, x: float, y: float, label: str, value: str, gap: float = 92, size: float = 10):
    text(c, x, y, label, size - 1, True, GREY)
    text(c, x + gap, y, value, size)


def box(c: Canvas, x: float, y: float, w: float, h: float, heading: str):
    c.setStrokeColor(RULE)
    c.setLineWidth(0.8)
    c.rect(x, y - h, w, h)
    text(c, x + 8, y - 14, heading, 8.5, True, GREY)


def footer(c: Canvas):
    text(c, 40, 24, SAMPLE_NOTE, 7, False, GREY)


def wrap(s: str, width: int) -> list[str]:
    out, line = [], ""
    for word in s.split():
        if len(line) + len(word) + 1 > width:
            out.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return out + [line] if line else out


# ---------------------------------------------------------------- rate confirmation (broker's own form)


def rate_confirmation(ld: dict, path: Path):
    car, shp, con = CARRIERS[ld["carrier"]], PARTIES[ld["shipper"]], PARTIES[ld["consignee"]]
    c = canvas(path, f"Rate confirmation {ld['load']}")
    c.setFillColor(HexColor("#24523f"))
    c.rect(0, H - 8, W, 8, fill=1, stroke=0)
    text(c, 40, H - 52, BROKER["name"], 16, True)
    text(c, 40, H - 67, f"{BROKER['city']}  ·  {BROKER['phone']}  ·  {BROKER['email']}  ·  {BROKER['mc']}", 8.5, False, GREY)
    rtext(c, W - 40, H - 52, "RATE CONFIRMATION", 17, True)
    rtext(c, W - 40, H - 67, "Carrier load agreement", 8.5)
    y = H - 104
    pair(c, 40, y, "Load #", ld["load"], 50)
    pair(c, 220, y, "Date", ld["rc_date"], 34)
    pair(c, 370, y, "Broker contact", BROKER["contact"], 76)

    box(c, 40, H - 122, W - 80, 74, "CARRIER")
    text(c, 48, H - 152, car["name"], 11, True)
    text(c, 48, H - 166, f"{car['mc']}  ·  {car['dot']}", 9.5)
    text(c, 48, H - 180, f"{car['city']}  ·  {car['phone']}", 9.5)

    for i, (title, party, (d, t), prefix) in enumerate(
        [("PICKUP", shp, ld["pickup"], "Pickup"), ("DELIVERY", con, ld["delivery"], "Delivery")]
    ):
        x = 40 + i * 270
        box(c, x, H - 210, 262, 96, title)
        text(c, x + 8, H - 240, party["name"], 11, True)
        text(c, x + 8, H - 254, party["city"], 9.5)
        pair(c, x + 8, H - 276, f"{prefix} date", d, 78, 9.5)
        pair(c, x + 8, H - 290, f"{prefix} time", t, 78, 9.5)

    y = H - 336
    pair(c, 40, y, "Equipment", ld["equipment"])
    pair(c, 40, y - 16, "Commodity", ld["commodity"])
    pair(c, 40, y - 32, "Pallets", str(ld["pieces"]))
    pair(c, 40, y - 48, "Weight (lbs)", f"{ld['weight']:,}")

    box(c, 330, H - 322, 242, 92, "RATE (USD)")
    rows = [("Linehaul", ld["linehaul"]), ("Fuel surcharge", ld["fuel"])]
    for j, (lab, amt) in enumerate(rows):
        text(c, 340, H - 350 - j * 17, lab, 10)
        rtext(c, 562, H - 350 - j * 17, money(amt), 10)
    c.setStrokeColor(RULE)
    c.line(340, H - 386, 562, H - 386)
    text(c, 340, H - 402, "Total rate", 10.5, True)
    rtext(c, 562, H - 402, money(ld["linehaul"] + ld["fuel"]), 10.5, True)

    y = H - 444
    text(c, 40, y, "TERMS", 8.5, True, GREY)
    text(c, 40, y - 18, "Detention", 9, True, GREY)
    for k, line in enumerate(wrap(DETENTION_TERMS, 78)):
        text(c, 132, y - 18 - k * 13, line, 9.5)
    text(c, 40, y - 52, "Payment terms", 9, True, GREY)
    text(c, 132, y - 52, "Net 30 from receipt of the carrier invoice and a signed proof of delivery.", 9.5)
    text(c, 40, y - 70, "Lumper", 9, True, GREY)
    text(c, 132, y - 70, "Reimbursed against a receipt only.", 9.5)
    text(
        c,
        40,
        y - 100,
        "The carrier must not re-broker, assign or interline this load. Any change to the agreed rate needs",
        8.5,
        False,
        GREY,
    )
    text(c, 40, y - 112, "written approval from the broker before the load delivers.", 8.5, False, GREY)

    y = 118
    c.setStrokeColor(RULE)
    c.line(40, y, 290, y)
    c.line(322, y, 572, y)
    text(c, 40, y - 14, "Carrier signature", 8.5, True, GREY)
    text(c, 322, y - 14, "Broker signature", 8.5, True, GREY)
    text(c, 40, y + 6, f"Signed electronically by {car['name']} dispatch {ld['rc_date']}", 8.5)
    text(c, 322, y + 6, f"Signed electronically by {BROKER['contact']} {ld['rc_date']}", 8.5)
    footer(c)
    c.save()


# ---------------------------------------------------------------- bill of lading (shipper's short form)


def bill_of_lading(ld: dict, path: Path):
    car, shp, con = CARRIERS[ld["carrier"]], PARTIES[ld["shipper"]], PARTIES[ld["consignee"]]
    c = canvas(path, f"Bill of lading {ld['bol']}")
    c.setStrokeColor(INK)
    c.setLineWidth(1.2)
    c.rect(30, 40, W - 60, H - 70)
    text(c, 40, H - 58, "STRAIGHT BILL OF LADING - SHORT FORM", 14, True)
    text(c, 40, H - 72, "Original - not negotiable", 8.5, False, GREY)
    pair(c, 380, H - 54, "BOL number", ld["bol"], 70)
    pair(c, 380, H - 70, "Ship date", ld["ship_date"], 70)
    pair(c, 380, H - 86, "Broker load #", ld["load"], 70)

    for i, (title, party) in enumerate([("SHIP FROM", shp), ("SHIP TO", con)]):
        x = 40 + i * 266
        box(c, x, H - 104, 258, 66, title)
        text(c, x + 8, H - 134, party["name"], 11, True)
        text(c, x + 8, H - 148, party["city"], 9.5)

    box(c, 40, H - 182, W - 80, 62, "CARRIER")
    text(c, 48, H - 212, car["name"], 11, True)
    text(c, 48, H - 226, car["mc"], 9.5)
    pair(c, 300, H - 212, "Trailer", f"53-{ld['seal'][-3:]}", 50, 9.5)
    pair(c, 300, H - 226, "Seal", ld["seal"], 50, 9.5)

    y = H - 270
    c.setFillColor(HexColor("#eef0f3"))
    c.rect(40, y - 6, W - 80, 20, fill=1, stroke=0)
    cols = [(48, "Handling units"), (148, "Type"), (220, "Weight (lbs)"), (318, "Description"), (500, "Hazmat")]
    for x, lab in cols:
        text(c, x, y, lab, 8.5, True, GREY)
    y -= 24
    for x, val in zip(
        [48, 148, 220, 318, 500], [str(ld["pieces"]), "Pallets", f"{ld['weight']:,}", ld["commodity"], "No"], strict=True
    ):
        text(c, x, y, val, 10)
    c.setStrokeColor(RULE)
    c.line(40, y - 10, W - 40, y - 10)
    text(c, 48, y - 30, "Freight charges: third party, billed to", 9, False, GREY)
    text(c, 220, y - 30, f"{BROKER['name']}, {BROKER['city']}", 9)
    text(c, 48, y - 48, "Special instructions", 9, True, GREY)
    note = (
        "Keep at 34°F. Do not break seal before delivery."
        if "Reefer" in ld["equipment"]
        else "Floor-loaded pallets. Do not double stack."
    )
    text(c, 160, y - 48, note, 9)

    y = 190
    for i, (lab, who, t) in enumerate(
        [
            ("Shipper signature", f"{shp['name']} shipping", f"{ld['ship_date']} {ld['pickup'][1]}"),
            ("Carrier signature", f"driver for {car['name']}", f"{ld['ship_date']} {ld['pickup'][1]}"),
        ]
    ):
        x = 40 + i * 266
        c.setStrokeColor(RULE)
        c.line(x, y, x + 250, y)
        text(c, x, y - 14, lab, 8.5, True, GREY)
        text(c, x, y + 6, f"Signed electronically by {who}", 8.5)
        text(c, x, y - 28, t, 8.5, False, GREY)
    text(
        c,
        40,
        120,
        "Received, subject to the classifications and tariffs in effect on the date of issue, the property described",
        7.5,
        False,
        GREY,
    )
    text(c, 40, 110, "above in apparent good order, except as noted.", 7.5, False, GREY)
    footer(c)
    c.save()


# ---------------------------------------------------------------- proof of delivery (carrier's e-POD app)


def proof_of_delivery(ld: dict, path: Path):
    car, con, pod = CARRIERS[ld["carrier"]], PARTIES[ld["consignee"]], ld["pod"]
    c = canvas(path, f"Proof of delivery {ld['load']}")
    c.setFillColor(HexColor("#1b2430"))
    c.rect(0, H - 70, W, 70, fill=1, stroke=0)
    text(c, 40, H - 42, "PROOF OF DELIVERY", 18, True, HexColor("#ffffff"))
    text(c, 40, H - 58, f"{car['name']}  ·  {car['mc']}  ·  e-POD", 9, False, HexColor("#cfd6df"))
    y = H - 108
    for lab, val in [("Load #", ld["load"]), ("BOL #", ld["bol"]), ("Delivered", pod["date"]), ("Time", pod["time"])]:
        pair(c, 40, y, lab, val, 110, 11)
        y -= 20
    box(c, 40, y - 4, 330, 62, "CONSIGNEE")
    text(c, 48, y - 34, con["name"], 11, True)
    text(c, 48, y - 48, con["city"], 9.5)
    y -= 92
    pair(c, 40, y, "Pieces received", f"{pod['pieces']} pallets", 110, 11)
    pair(c, 40, y - 20, "Exceptions", pod["exceptions"], 110, 11)
    pair(c, 40, y - 40, "Received by", pod["receiver"], 110, 11)
    y -= 92
    c.setStrokeColor(RULE)
    c.line(40, y, 330, y)
    text(c, 40, y - 14, "Receiver signature", 8.5, True, GREY)
    if pod["signed"]:
        c.setStrokeColor(HexColor("#26314a"))
        c.setLineWidth(1.4)
        p = c.beginPath()
        p.moveTo(60, y + 8)
        for k in range(1, 40):
            p.lineTo(60 + k * 4.5, y + 8 + 9 * math.sin(k / 2.2) * (1 - k / 60))
        c.drawPath(p)
        text(c, 220, y + 6, f"Signed electronically by {pod['receiver']} {pod['date']} {pod['time']}", 8)
    text(
        c, 40, y - 40, "GPS location recorded at delivery. Photos of the freight are held in the carrier's app.", 8.5, False, GREY
    )
    footer(c)
    c.save()


def photo_pod(ld: dict, path: Path):
    """A phone photo of the consignee's own paper delivery receipt, signed by hand. No text layer."""
    car, con, pod = CARRIERS[ld["carrier"]], PARTIES[ld["consignee"]], ld["pod"]
    rnd = random.Random(24829)
    pw, ph = 1275, 1650
    paper = Image.new("RGB", (pw, ph), (247, 244, 236))
    d = ImageDraw.Draw(paper)
    fonts = Path("/System/Library/Fonts/Supplemental")
    sans = lambda s: ImageFont.truetype(str(fonts / "Arial.ttf"), s)  # noqa: E731
    bold = lambda s: ImageFont.truetype(str(fonts / "Arial Bold.ttf"), s)  # noqa: E731
    hand = lambda s: ImageFont.truetype(str(fonts / "Bradley Hand Bold.ttf"), s)  # noqa: E731
    ink, pen = (40, 44, 52), (28, 46, 110)
    d.text((80, 80), con["name"].upper(), font=bold(44), fill=ink)
    d.text((80, 136), f"{con['city']}  -  Receiving", font=sans(28), fill=ink)
    d.text((80, 210), "DELIVERY RECEIPT", font=bold(52), fill=ink)
    rows = [
        ("Carrier", car["name"]),
        ("Load / PO", ld["load"]),
        ("BOL", ld["bol"]),
        ("Date", pod["date"]),
        ("Time in", pod["time"]),
        ("Pallets received", str(pod["pieces"])),
        ("OS&D / damage", "none" if pod["exceptions"] == "None" else pod["exceptions"]),
        ("Received by (print)", pod["receiver"]),
    ]
    y = 330
    for lab, val in rows:
        d.text((80, y), lab, font=sans(30), fill=ink)
        d.line((470, y + 40, 1180, y + 40), fill=(120, 120, 120), width=2)
        d.text((490 + rnd.randint(-6, 6), y - 6 + rnd.randint(-3, 3)), val, font=hand(44), fill=pen)
        y += 100
    d.text((80, y + 40), "Signature", font=sans(30), fill=ink)
    d.line((470, y + 80, 1180, y + 80), fill=(120, 120, 120), width=2)
    sig = Image.new("RGBA", (700, 160), (0, 0, 0, 0))
    ImageDraw.Draw(sig).text((10, 10), "RWhitfield", font=hand(92), fill=pen + (255,))
    sig = sig.transform(sig.size, Image.Transform.AFFINE, (1, 0.32, -30, 0, 1, 0), resample=Image.Resampling.BICUBIC)
    paper.paste(sig, (480, y - 40), sig)
    d.line([(500, y + 74), (640, y + 66), (820, y + 70)], fill=pen, width=4)
    d.text((80, ph - 120), SAMPLE_NOTE, font=sans(22), fill=(120, 120, 120))
    # photograph it: a little rotation, a desk behind, uneven light, slight blur
    paper = paper.rotate(-2.3, expand=True, fillcolor=(92, 78, 64), resample=Image.Resampling.BICUBIC)
    desk = Image.new("RGB", (paper.width + 160, paper.height + 160), (92, 78, 64))
    desk.paste(paper, (80, 70))
    shade = Image.new("L", desk.size, 0)
    sd = ImageDraw.Draw(shade)
    for r in range(0, max(desk.size), 12):
        sd.ellipse((-r, -r, r, r), outline=min(70, r // 28))
    desk = Image.composite(Image.new("RGB", desk.size, (30, 26, 22)), desk, shade.filter(ImageFilter.GaussianBlur(40)))
    desk = desk.filter(ImageFilter.GaussianBlur(0.8)).resize(
        (desk.width * 2 // 3, desk.height * 2 // 3), Image.Resampling.LANCZOS
    )
    desk.save(path, "JPEG", quality=82, optimize=True)


# ---------------------------------------------------------------- carrier invoices (two layouts)


def invoice_a(ld: dict, path: Path):
    """The layout most of the sample carriers' billing software produces. Ladebook has a template for it."""
    car, inv = CARRIERS[ld["carrier"]], ld["invoice"]
    c = canvas(path, f"Invoice {inv['number']}")
    text(c, 40, H - 56, car["name"], 17, True)
    text(c, 40, H - 72, f"{car['city']}  ·  {car['phone']}  ·  {car['email']}", 8.5, False, GREY)
    text(c, 40, H - 84, f"{car['mc']}  ·  {car['dot']}", 8.5, False, GREY)
    rtext(c, W - 40, H - 56, "INVOICE", 22, True)
    y = H - 122
    for lab, val in [
        ("Invoice #", inv["number"]),
        ("Invoice date", inv["date"]),
        ("Load #", inv["load_as_printed"]),
        ("Terms", "Net 30"),
    ]:
        pair(c, 360, y, lab, val, 80)
        y -= 16
    box(c, 40, H - 112, 280, 62, "BILL TO")
    text(c, 48, H - 142, BROKER["name"], 11, True)
    text(c, 48, H - 156, BROKER["city"], 9.5)

    y = H - 220
    c.setFillColor(HexColor("#eef0f3"))
    c.rect(40, y - 6, W - 80, 20, fill=1, stroke=0)
    text(c, 48, y, "Description", 8.5, True, GREY)
    rtext(c, W - 48, y, "Amount", 8.5, True)
    y -= 26
    for lab, amt in inv["lines"]:
        text(c, 48, y, lab, 10)
        if lab == "Detention":
            text(c, 160, y, "3.5 hrs at $50.00/hr, consignee", 9, False, GREY)
        rtext(c, W - 48, y, money(amt), 10)
        y -= 20
    c.setStrokeColor(RULE)
    c.line(40, y + 8, W - 40, y + 8)
    text(c, 380, y - 10, "Total due", 11, True)
    rtext(c, W - 48, y - 10, money(sum(a for _, a in inv["lines"])), 11, True)

    y -= 70
    text(c, 40, y, "Remit to", 9, True, GREY)
    if inv["remit"] == "factor":
        text(c, 120, y, f"{FACTOR['name']}, {FACTOR['city']}", 10)
        text(
            c,
            40,
            y - 18,
            f"This invoice has been assigned to {FACTOR['name']}. Pay only to the remit-to party above.",
            8.5,
            False,
            GREY,
        )
    else:
        text(c, 120, y, f"{car['name']}, {car['city']}", 10)
    text(
        c,
        40,
        y - 44,
        "Proof of delivery and bill of lading attached. Questions: reply to the email address above.",
        8.5,
        False,
        GREY,
    )
    footer(c)
    c.save()


def invoice_b(ld: dict, path: Path):
    """A carrier's home-made layout, different labels and order. Ladebook has no template for it."""
    car, inv = CARRIERS[ld["carrier"]], ld["invoice"]
    c = canvas(path, f"Statement {inv['number']}")
    c.setFillColor(HexColor("#6b3e1f"))
    c.rect(40, H - 90, 6, 52, fill=1, stroke=0)
    text(c, 56, H - 58, car["name"].upper(), 15, True)
    text(c, 56, H - 74, "STATEMENT OF CHARGES", 10, True, GREY)
    text(c, 56, H - 87, f"{car['city']}  ·  {car['phone']}", 8.5, False, GREY)
    y = H - 130
    text(c, 40, y, "Inv. No.", 9, True, GREY)
    text(c, 40, y - 14, inv["number"], 11)
    text(c, 180, y, "Inv. Date", 9, True, GREY)
    text(c, 180, y - 14, inv["date"], 11)
    text(c, 320, y, "Pro / Load", 9, True, GREY)
    text(c, 320, y - 14, inv["load_as_printed"], 11)
    text(c, 460, y, "MC", 9, True, GREY)
    text(c, 460, y - 14, car["mc"].replace("MC ", ""), 11)
    y -= 60
    text(c, 40, y, f"To: {BROKER['name']}, {BROKER['city']}", 10)
    y -= 36
    for lab, amt in inv["lines"]:
        text(c, 40, y, lab, 11)
        c.setStrokeColor(RULE)
        c.setDash(1, 3)
        c.line(110, y + 3, 470, y + 3)
        c.setDash()
        rtext(c, 572, y, money(amt), 11)
        y -= 22
    y -= 8
    text(c, 40, y, "Amount Due", 12, True)
    rtext(c, 572, y, money(sum(a for _, a in inv["lines"])), 12, True)
    y -= 40
    text(c, 40, y, "Pay To", 9, True, GREY)
    text(c, 100, y, f"{car['name']}, {car['city']}", 10)
    text(c, 40, y - 16, "Payment due 30 days from invoice date.", 9, False, GREY)
    footer(c)
    c.save()


def main():
    for ld in LOADS:
        n = ld["load"].split("-")[1]
        rate_confirmation(ld, OUT / f"rc-{n}.pdf")
        bill_of_lading(ld, OUT / f"bol-{n}.pdf")
        if ld["pod"]["format"] == "photo":
            photo_pod(ld, OUT / f"pod-{n}.jpg")
        else:
            proof_of_delivery(ld, OUT / f"pod-{n}.pdf")
        (invoice_b if ld["invoice"]["layout"] == "b" else invoice_a)(ld, OUT / f"inv-{n}.pdf")
    index = [{**f, "media": "image" if f["file"].endswith(".jpg") else "pdf"} for f in sample_files()]
    (OUT / "index.json").write_text(json.dumps({"broker": BROKER["name"], "documents": index}, indent=1) + "\n")
    print("wrote", len(list(OUT.glob("*.pdf"))), "PDFs,", len(list(OUT.glob("*.jpg"))), "photo and index.json")


if __name__ == "__main__":
    main()
