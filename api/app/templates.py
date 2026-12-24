"""Layouts Ladebook knows. A template says where each field sits relative to its printed label. A document matches
a template when every fingerprint phrase appears in its text layer; anything else is read by label only, with
lower confidence, and its fields go to review."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Loc:
    how: str  # right | row_amount | below | above | first_line | search
    label: str = ""
    line: int = 1  # for below: which line under the label
    pattern: str | None = None  # pull the value out of the located text with this regex
    wrap: bool = False  # text that runs onto the next line(s)


@dataclass(frozen=True)
class Template:
    id: str
    name: str
    doc_type: str
    fingerprint: tuple[str, ...]
    fields: dict[str, Loc] = field(default_factory=dict)


L = Loc

TEMPLATES = [
    Template(
        "sweetgum-rc",
        "Sweetgum rate confirmation",
        "rate_confirmation",
        ("RATE CONFIRMATION", "Sweetgum Freight Brokerage"),
        {
            "load_number": L("right", "Load #"),
            "rc_date": L("right", "Date"),
            "carrier_name": L("below", "CARRIER", 1),
            "carrier_mc": L("below", "CARRIER", 2, pattern=r"MC \d{5,8}"),
            "pickup_name": L("below", "PICKUP", 1),
            "pickup_city": L("below", "PICKUP", 2),
            "pickup_date": L("right", "Pickup date"),
            "delivery_name": L("below", "DELIVERY", 1),
            "delivery_city": L("below", "DELIVERY", 2),
            "delivery_date": L("right", "Delivery date"),
            "equipment": L("right", "Equipment"),
            "commodity": L("right", "Commodity"),
            "pieces": L("right", "Pallets"),
            "weight_lbs": L("right", "Weight (lbs)"),
            "linehaul": L("row_amount", "Linehaul"),
            "fuel_surcharge": L("row_amount", "Fuel surcharge"),
            "total_rate": L("row_amount", "Total rate"),
            "detention_terms": L("right", "Detention", wrap=True),
            "payment_terms": L("right", "Payment terms", wrap=True),
        },
    ),
    Template(
        "short-form-bol",
        "Short-form bill of lading",
        "bill_of_lading",
        ("STRAIGHT BILL OF LADING",),
        {
            "bol_number": L("right", "BOL number"),
            "ship_date": L("right", "Ship date"),
            "load_number": L("right", "Broker load #"),
            "shipper_name": L("below", "SHIP FROM", 1),
            "shipper_city": L("below", "SHIP FROM", 2),
            "consignee_name": L("below", "SHIP TO", 1),
            "consignee_city": L("below", "SHIP TO", 2),
            "carrier_name": L("below", "CARRIER", 1),
            "seal_number": L("right", "Seal"),
            "pieces": L("below", "Handling units", 1),
            "weight_lbs": L("below", "Weight (lbs)", 1),
            "commodity": L("below", "Description", 1),
            "shipper_signed": L("above", "Shipper signature"),
            "carrier_signed": L("above", "Carrier signature"),
        },
    ),
    Template(
        "carrier-epod",
        "Carrier e-POD",
        "proof_of_delivery",
        ("PROOF OF DELIVERY", "Received by"),
        {
            "load_number": L("right", "Load #"),
            "bol_number": L("right", "BOL #"),
            "delivered_date": L("right", "Delivered"),
            "delivered_time": L("right", "Time"),
            "consignee_name": L("below", "CONSIGNEE", 1),
            "pieces_received": L("right", "Pieces received"),
            "exceptions": L("right", "Exceptions"),
            "receiver_name": L("right", "Received by"),
            "receiver_signed": L("above", "Receiver signature"),
        },
    ),
    Template(
        "carrier-invoice-a",
        "Carrier invoice (common billing layout)",
        "carrier_invoice",
        ("INVOICE", "Remit to", "Total due"),
        {
            "carrier_name": L("first_line"),
            "carrier_mc": L("search", pattern=r"MC \d{5,8}"),
            "invoice_number": L("right", "Invoice #"),
            "invoice_date": L("right", "Invoice date"),
            "load_number": L("right", "Load #"),
            "terms": L("right", "Terms"),
            "linehaul": L("row_amount", "Linehaul"),
            "fuel_surcharge": L("row_amount", "Fuel surcharge"),
            "detention": L("row_amount", "Detention"),
            "lumper": L("row_amount", "Lumper"),
            "approval_number": L("right", "Approval #"),
            "total": L("row_amount", "Total due"),
            "remit_to": L("right", "Remit to"),
        },
    ),
]


def match(text: str) -> Template | None:
    for t in TEMPLATES:
        if all(f in text for f in t.fingerprint):
            return t
    return None
