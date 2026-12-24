"""The fictional sample set: one Atlanta freight brokerage, four loads, the paperwork for each.

Every business here is invented and was name-checked. Phone numbers are in the 555-0100 to 555-0199 range set aside
for fiction, email addresses are at example.com, and MC and USDOT numbers sit outside the ranges issued so far.
Addresses are given to the town and ZIP code only.

Four loads, each with a story:
  ATL-24811  clean: every document agrees, ready to pay.
  ATL-24817  the carrier invoice is $175.00 over the agreed rate (detention billed without the approval number).
  ATL-24823  two pallets short on the proof of delivery; the carrier invoice is a layout with no template.
  ATL-24829  the invoice's load number has two digits swapped, it is payable to a factoring company, and the
             proof of delivery is a phone photo with no text layer.
"""

BROKER = {
    "name": "Sweetgum Freight Brokerage",
    "short": "Sweetgum Freight",
    "city": "Atlanta, GA 30318",
    "phone": "(404) 555-0134",
    "email": "loads@example.com",
    "mc": "MC 9402116",
    "contact": "Tasha Greer",
}

CARRIERS = {
    "halvorsen": {
        "name": "Halvorsen Ridge Transport",
        "mc": "MC 9412207",
        "dot": "USDOT 9830114",
        "city": "Macon, GA 31206",
        "phone": "(478) 555-0117",
        "email": "billing.halvorsen@example.com",
    },
    "cobalt": {
        "name": "Cobalt Mule Trucking",
        "mc": "MC 9415530",
        "dot": "USDOT 9834471",
        "city": "Chattanooga, TN 37406",
        "phone": "(423) 555-0162",
        "email": "office.cobaltmule@example.com",
    },
    "pecan": {
        "name": "Twin Pecan Carriers",
        "mc": "MC 9418841",
        "dot": "USDOT 9838025",
        "city": "Valdosta, GA 31601",
        "phone": "(229) 555-0148",
        "email": "dispatch.twinpecan@example.com",
    },
    "okefen": {
        "name": "Okefen Haulers",
        "mc": "MC 9420379",
        "dot": "USDOT 9841390",
        "city": "Waycross, GA 31501",
        "phone": "(912) 555-0105",
        "email": "okefen.haulers@example.com",
    },
}

FACTOR = {"name": "Pinecone Ledger Factoring", "city": "Alpharetta, GA 30009"}

PARTIES = {
    "lumen": {"name": "Lumen Peach Foods", "city": "Forest Park, GA 30297"},
    "tallgrass": {"name": "Tallgrass Paper Goods", "city": "Augusta, GA 30906"},
    "bright_clt": {"name": "Bright Acre Grocers DC", "city": "Charlotte, NC 28208"},
    "bright_jax": {"name": "Bright Acre Grocers DC", "city": "Jacksonville, FL 32254"},
    "fennimore_bna": {"name": "Fennimore & Teal Home", "city": "Nashville, TN 37210"},
    "fennimore_bhm": {"name": "Fennimore & Teal Home", "city": "Birmingham, AL 35211"},
}

DETENTION_TERMS = "Detention $50.00/hr after 2 hrs free, only with a broker approval number shown on the invoice."

LOADS = [
    {
        "load": "ATL-24811",
        "rc_date": "02/26/2027",
        "carrier": "halvorsen",
        "shipper": "lumen",
        "consignee": "bright_clt",
        "pickup": ("03/01/2027", "08:00"),
        "delivery": ("03/02/2027", "06:00"),
        "equipment": "53' Reefer, 34°F continuous",
        "commodity": "Canned peaches",
        "pieces": 24,
        "weight": 38400,
        "linehaul": 1850.00,
        "fuel": 210.00,
        "bol": "BOL-660231",
        "seal": "4471902",
        "ship_date": "03/01/2027",
        "pod": {
            "date": "03/02/2027",
            "time": "05:40",
            "receiver": "D. Okafor",
            "signed": True,
            "pieces": 24,
            "exceptions": "None",
            "format": "pdf",
        },
        "invoice": {
            "number": "HRT-10482",
            "date": "03/03/2027",
            "lines": [("Linehaul", 1850.00), ("Fuel surcharge", 210.00)],
            "load_as_printed": "ATL-24811",
            "remit": None,
            "layout": "a",
        },
    },
    {
        "load": "ATL-24817",
        "rc_date": "02/27/2027",
        "carrier": "cobalt",
        "shipper": "tallgrass",
        "consignee": "fennimore_bna",
        "pickup": ("03/02/2027", "07:00"),
        "delivery": ("03/03/2027", "09:00"),
        "equipment": "53' Dry Van",
        "commodity": "Paper towels and tissue",
        "pieces": 26,
        "weight": 21800,
        "linehaul": 1425.00,
        "fuel": 165.00,
        "bol": "BOL-660245",
        "seal": "4472038",
        "ship_date": "03/02/2027",
        "pod": {
            "date": "03/03/2027",
            "time": "12:31",
            "receiver": "K. Brandt",
            "signed": True,
            "pieces": 26,
            "exceptions": "None",
            "format": "pdf",
        },
        "invoice": {
            "number": "CMT-2207",
            "date": "03/04/2027",
            "lines": [("Linehaul", 1425.00), ("Fuel surcharge", 165.00), ("Detention", 175.00)],
            "load_as_printed": "ATL-24817",
            "remit": None,
            "layout": "a",
        },
    },
    {
        "load": "ATL-24823",
        "rc_date": "03/01/2027",
        "carrier": "pecan",
        "shipper": "lumen",
        "consignee": "bright_jax",
        "pickup": ("03/03/2027", "10:00"),
        "delivery": ("03/04/2027", "07:00"),
        "equipment": "53' Reefer, 34°F continuous",
        "commodity": "Canned peaches",
        "pieces": 24,
        "weight": 36900,
        "linehaul": 1280.00,
        "fuel": 145.00,
        "bol": "BOL-660259",
        "seal": "4472115",
        "ship_date": "03/03/2027",
        "pod": {
            "date": "03/04/2027",
            "time": "06:55",
            "receiver": "M. Delgado",
            "signed": True,
            "pieces": 22,
            "exceptions": "2 pallets short. Seal intact on arrival.",
            "format": "pdf",
        },
        "invoice": {
            "number": "TPC-0391",
            "date": "03/05/2027",
            "lines": [("Line Haul", 1280.00), ("FSC", 145.00)],
            "load_as_printed": "ATL-24823",
            "remit": None,
            "layout": "b",
        },
    },
    {
        "load": "ATL-24829",
        "rc_date": "03/02/2027",
        "carrier": "okefen",
        "shipper": "tallgrass",
        "consignee": "fennimore_bhm",
        "pickup": ("03/04/2027", "06:00"),
        "delivery": ("03/04/2027", "16:00"),
        "equipment": "53' Dry Van",
        "commodity": "Paper towels and tissue",
        "pieces": 18,
        "weight": 15200,
        "linehaul": 980.00,
        "fuel": 110.00,
        "bol": "BOL-660266",
        "seal": "4472190",
        "ship_date": "03/04/2027",
        "pod": {
            "date": "03/04/2027",
            "time": "15:47",
            "receiver": "R. Whitfield",
            "signed": True,
            "pieces": 18,
            "exceptions": "None",
            "format": "photo",
        },
        "invoice": {
            "number": "OKH-5520",
            "date": "03/05/2027",
            "lines": [("Linehaul", 980.00), ("Fuel surcharge", 110.00)],
            "load_as_printed": "ATL-24892",
            "remit": "factor",
            "layout": "a",
        },
    },
]


def money(x: float) -> str:
    return f"${x:,.2f}"


def sample_files() -> list[dict[str, str]]:
    """Every sample document: id, file name, type and load, in reading order."""
    out = []
    for ld in LOADS:
        n = ld["load"].split("-")[1]
        out.append({"id": f"rc-{n}", "file": f"rc-{n}.pdf", "type": "rate_confirmation", "load": ld["load"]})
        out.append({"id": f"bol-{n}", "file": f"bol-{n}.pdf", "type": "bill_of_lading", "load": ld["load"]})
        ext = "jpg" if ld["pod"]["format"] == "photo" else "pdf"
        out.append({"id": f"pod-{n}", "file": f"pod-{n}.{ext}", "type": "proof_of_delivery", "load": ld["load"]})
        out.append({"id": f"inv-{n}", "file": f"inv-{n}.pdf", "type": "carrier_invoice", "load": ld["load"]})
    return out
