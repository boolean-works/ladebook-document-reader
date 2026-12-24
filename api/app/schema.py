"""The four document types Ladebook reads, the fields each one has, and the label wordings it accepts when a layout
has no template of its own."""

from __future__ import annotations

from dataclasses import dataclass, field

DOC_TYPES = {
    "rate_confirmation": "Rate confirmation",
    "bill_of_lading": "Bill of lading",
    "proof_of_delivery": "Proof of delivery",
    "carrier_invoice": "Carrier invoice",
}


@dataclass(frozen=True)
class Spec:
    key: str
    label: str
    kind: str
    required: bool = True
    optional: bool = False  # may legitimately be absent (an invoice with no detention line)
    aliases: tuple[str, ...] = field(default_factory=tuple)


S = Spec

SCHEMAS: dict[str, list[Spec]] = {
    "rate_confirmation": [
        S("load_number", "Load #", "load", aliases=("Load #", "Load No.", "Load Number", "Order #", "Reference #")),
        S("rc_date", "Confirmation date", "date", False, aliases=("Date", "Confirmation date")),
        S("carrier_name", "Carrier", "text", aliases=("Carrier", "Carrier name")),
        S("carrier_mc", "Carrier MC #", "mc", aliases=("MC #", "MC", "Carrier MC")),
        S("pickup_name", "Shipper", "text", False, aliases=("Shipper", "Pickup")),
        S("pickup_city", "Pickup location", "text", False, aliases=("Origin", "Pickup location")),
        S("pickup_date", "Pickup date", "date", aliases=("Pickup date", "Pick up date", "Ship date")),
        S("delivery_name", "Consignee", "text", False, aliases=("Consignee", "Delivery")),
        S("delivery_city", "Delivery location", "text", False, aliases=("Destination", "Delivery location")),
        S("delivery_date", "Delivery date", "date", aliases=("Delivery date", "Deliver by", "Drop date")),
        S("equipment", "Equipment", "text", False, aliases=("Equipment", "Trailer type")),
        S("commodity", "Commodity", "text", False, aliases=("Commodity", "Description")),
        S("pieces", "Pallets", "int", False, aliases=("Pallets", "Pieces", "Handling units")),
        S("weight_lbs", "Weight (lbs)", "int", False, aliases=("Weight (lbs)", "Weight", "Lbs")),
        S("linehaul", "Linehaul", "money", aliases=("Linehaul", "Line haul", "Line Haul", "Flat rate", "Freight")),
        S("fuel_surcharge", "Fuel surcharge", "money", False, aliases=("Fuel surcharge", "FSC", "Fuel")),
        S("total_rate", "Total rate", "money", aliases=("Total rate", "Total", "Total carrier pay", "Agreed rate")),
        S("detention_terms", "Detention terms", "text", False, aliases=("Detention",)),
        S("payment_terms", "Payment terms", "text", False, aliases=("Payment terms", "Terms")),
    ],
    "bill_of_lading": [
        S("bol_number", "BOL #", "ref", aliases=("BOL number", "BOL #", "BOL No.", "Bill of lading #")),
        S("load_number", "Broker load #", "load", aliases=("Broker load #", "Load #", "PO #", "Reference #")),
        S("ship_date", "Ship date", "date", aliases=("Ship date", "Date")),
        S("shipper_name", "Ship from", "text", False, aliases=("Ship from", "Shipper")),
        S("shipper_city", "Ship from location", "text", False),
        S("consignee_name", "Ship to", "text", False, aliases=("Ship to", "Consignee")),
        S("consignee_city", "Ship to location", "text", False),
        S("carrier_name", "Carrier", "text", aliases=("Carrier", "Carrier name")),
        S("seal_number", "Seal #", "ref", False, aliases=("Seal", "Seal #", "Seal number")),
        S("pieces", "Handling units", "int", aliases=("Handling units", "Pieces", "Pallets", "Units")),
        S("weight_lbs", "Weight (lbs)", "int", False, aliases=("Weight (lbs)", "Weight")),
        S("commodity", "Description", "text", False, aliases=("Description", "Commodity")),
        S("shipper_signed", "Shipper signature", "signature", False),
        S("carrier_signed", "Carrier signature", "signature", False),
    ],
    "proof_of_delivery": [
        S("load_number", "Load #", "load", aliases=("Load #", "Load / PO", "Load No.", "PO #")),
        S("bol_number", "BOL #", "ref", False, aliases=("BOL #", "BOL", "BOL number")),
        S("delivered_date", "Delivered", "date", aliases=("Delivered", "Delivery date", "Date")),
        S("delivered_time", "Time", "time", False, aliases=("Time", "Time in", "Arrival time")),
        S("consignee_name", "Consignee", "text", False, aliases=("Consignee",)),
        S("pieces_received", "Pieces received", "int", aliases=("Pieces received", "Pallets received", "Pieces", "Qty received")),
        S("exceptions", "Exceptions", "text", aliases=("Exceptions", "OS&D / damage", "OS&D", "Damage", "Notes")),
        S("receiver_name", "Received by", "text", aliases=("Received by", "Received by (print)", "Receiver")),
        S("receiver_signed", "Receiver signature", "signature"),
    ],
    "carrier_invoice": [
        S(
            "invoice_number",
            "Invoice #",
            "ref",
            aliases=("Invoice #", "Invoice No.", "Invoice No", "Invoice number", "Inv. No.", "Inv #"),
        ),
        S("invoice_date", "Invoice date", "date", aliases=("Invoice date", "Inv. Date", "Date")),
        S("carrier_name", "Carrier", "text"),
        S("carrier_mc", "Carrier MC #", "mc", False, aliases=("MC #", "MC", "MC No.")),
        S("load_number", "Load #", "load", aliases=("Load #", "Load No.", "Load number", "Pro / Load", "PRO #", "Reference #")),
        S("linehaul", "Linehaul", "money", aliases=("Linehaul", "Line Haul", "Line haul", "Freight charge", "Flat rate")),
        S("fuel_surcharge", "Fuel surcharge", "money", False, aliases=("Fuel surcharge", "FSC", "Fuel")),
        S("detention", "Detention", "money", False, True, aliases=("Detention",)),
        S("lumper", "Lumper", "money", False, True, aliases=("Lumper", "Lumper fee")),
        S("approval_number", "Approval #", "ref", False, True, aliases=("Approval #", "Approval number", "Auth #")),
        S(
            "total",
            "Total due",
            "money",
            aliases=("Total due", "Amount Due", "Amount due", "Balance due", "Invoice total", "Total"),
        ),
        S("remit_to", "Remit to", "text", aliases=("Remit to", "Pay To", "Pay to", "Remit payment to")),
        S("terms", "Terms", "text", False, aliases=("Terms", "Payment terms")),
    ],
}

KEYWORDS = {
    "rate_confirmation": ("rate confirmation", "rate con", "load confirmation", "carrier load agreement"),
    "bill_of_lading": ("bill of lading",),
    "proof_of_delivery": ("proof of delivery", "delivery receipt", "e-pod"),
    "carrier_invoice": ("invoice", "statement of charges", "amount due", "remit to"),
}


def spec(doc_type: str, key: str) -> Spec:
    return next(s for s in SCHEMAS[doc_type] if s.key == key)


def guess_type(text: str) -> str | None:
    """Which document this is, from its words. The first strong title wins; otherwise the most keyword hits."""
    t = text.lower()
    for dt in ("bill_of_lading", "proof_of_delivery", "rate_confirmation"):
        if any(k in t[:400] for k in KEYWORDS[dt]):
            return dt
    scores = {dt: sum(t.count(k) for k in ks) for dt, ks in KEYWORDS.items()}
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] else None
