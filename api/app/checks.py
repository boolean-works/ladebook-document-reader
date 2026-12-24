"""Cross-document checks: the paperwork for one load, compared against itself.

Documents are grouped by load number, anchored on the rate confirmation. A document whose load number is one or two
keystrokes away from a rate confirmation's (a typo, two digits swapped) is matched to it only if the carrier agrees
too, and the mismatch is reported rather than hidden.

Verdict per load:
  hold    at least one check failed (billed over the agreed rate, short pallets, unsigned POD, wrong carrier)
  review  a warning, or a field still waiting for a person to check it
  ready   everything agrees and every field is confirmed or read with high confidence
"""

from __future__ import annotations

import re
from datetime import date

from .fields import as_cents, dollars
from .models import CheckResponse, ExtractedDocument, Finding, LoadResult

ORDER = ("rate_confirmation", "bill_of_lading", "proof_of_delivery", "carrier_invoice")
NAMES = {
    "rate_confirmation": "rate confirmation",
    "bill_of_lading": "bill of lading",
    "proof_of_delivery": "proof of delivery",
    "carrier_invoice": "carrier invoice",
}


def _v(doc: ExtractedDocument | None, key: str) -> str | None:
    if not doc:
        return None
    f = next((f for f in doc.fields if f.key == key), None)
    return f.value if f else None


def _same_name(a: str | None, b: str | None) -> bool:
    norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())  # noqa: E731
    return bool(a and b) and norm(a) == norm(b)


def _starts_with_name(remit: str | None, name: str | None) -> bool:
    norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())  # noqa: E731
    return bool(remit and name) and norm(remit).startswith(norm(name))


def distance(a: str, b: str) -> int:
    """Edit distance counting a swap of two neighbouring characters as one edit (optimal string alignment)."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)]


def _day(iso: str | None) -> str:
    if not iso:
        return "no date"
    y, m, d = (int(x) for x in iso.split("-"))
    return date(y, m, d).strftime("%-d %b %Y")


def _ref(doc: ExtractedDocument | None, *keys: str) -> list[dict[str, str]]:
    return [{"doc_id": doc.id, "key": k} for k in keys] if doc else []


def check(docs: list[ExtractedDocument]) -> CheckResponse:
    rcs = {(_v(d, "load_number") or ""): d for d in docs if d.doc_type == "rate_confirmation" and _v(d, "load_number")}
    groups: dict[str, dict[str, ExtractedDocument]] = {k: {"rate_confirmation": d} for k, d in rcs.items()}
    typos: dict[tuple[str, str], str] = {}  # (load, doc id) -> load number as printed
    unmatched: list[str] = []
    for d in docs:
        if d.doc_type == "rate_confirmation" and _v(d, "load_number") in rcs:
            continue
        load = _v(d, "load_number")
        if d.doc_type not in ORDER[1:] or not load:
            unmatched.append(d.id)
            continue
        target = load if load in rcs else None
        if not target:
            close = [k for k in rcs if distance(k, load) <= 2]
            # Only trust a near miss when the carrier agrees as well (the POD from the consignee may not name one).
            close = [
                k for k in close if not _v(d, "carrier_name") or _same_name(_v(d, "carrier_name"), _v(rcs[k], "carrier_name"))
            ]
            if len(close) == 1:
                target = close[0]
                typos[(target, d.id)] = load
        if not target or d.doc_type in groups[target]:
            unmatched.append(d.id)
            continue
        groups[target][d.doc_type] = d

    loads = [_load(k, g, typos, docs) for k, g in groups.items()]
    return CheckResponse(loads=sorted(loads, key=lambda x: x.load_number), unmatched=unmatched)


def _load(
    load: str, g: dict[str, ExtractedDocument], typos: dict[tuple[str, str], str], all_docs: list[ExtractedDocument]
) -> LoadResult:
    rc, bol, pod, inv = (g.get(t) for t in ORDER)
    out: list[Finding] = []

    def add(check: str, severity: str, title: str, detail: str, refs: list[dict[str, str]] | None = None) -> None:
        out.append(Finding(id=f"{load}:{check}", check=check, severity=severity, title=title, detail=detail, refs=refs or []))

    missing = [NAMES[t] for t in ORDER if t not in g]
    if missing:
        add(
            "complete",
            "warn",
            f"Missing: {', '.join(missing)}",
            "Don't pay the carrier until the signed proof of delivery and the invoice are both in."
            if "proof of delivery" in missing or "carrier invoice" in missing
            else "Add the missing paperwork to finish the checks.",
        )
    else:
        add(
            "complete",
            "pass",
            "All four documents are here",
            "Rate confirmation, bill of lading, proof of delivery and carrier invoice.",
        )

    wrong = [(d, typos[(load, d.id)]) for d in g.values() if (load, d.id) in typos]
    if wrong:
        d, printed = wrong[0]
        add(
            "load_numbers",
            "warn",
            f"The {NAMES[d.doc_type]} says {printed}",
            f"The rate confirmation is {load}. Matched on the carrier because the numbers are one keystroke apart. "
            f"Ask for a corrected "
            f"{NAMES[d.doc_type]} so it files under the right load.",
            _ref(d, "load_number") + _ref(rc, "load_number"),
        )
    else:
        add(
            "load_numbers",
            "pass",
            f"Load number {load} on every document",
            "Every document in this load carries the same load number.",
            [r for d in g.values() for r in _ref(d, "load_number")],
        )

    if bol and pod:
        b, p = _v(bol, "bol_number"), _v(pod, "bol_number")
        if b and p and b != p:
            add(
                "bol_numbers",
                "fail",
                "BOL numbers don't match",
                f"The bill of lading is {b}; the proof of delivery says {p}.",
                _ref(bol, "bol_number") + _ref(pod, "bol_number"),
            )
        elif b and p:
            add(
                "bol_numbers",
                "pass",
                f"BOL {b} on both",
                "The proof of delivery is for this bill of lading.",
                _ref(bol, "bol_number") + _ref(pod, "bol_number"),
            )

    agreed = as_cents(_v(rc, "total_rate"))
    billed = as_cents(_v(inv, "total"))
    if rc and inv and agreed is not None and billed is not None:
        if billed == agreed:
            add(
                "rate",
                "pass",
                f"Billed {dollars(billed)}, as agreed",
                "The invoice total matches the rate confirmation.",
                _ref(inv, "total") + _ref(rc, "total_rate"),
            )
        elif billed > agreed:
            extras = []
            for key, name in (("linehaul", "linehaul"), ("fuel_surcharge", "fuel surcharge")):
                a, b = as_cents(_v(rc, key)), as_cents(_v(inv, key))
                if a is not None and b is not None and b > a:
                    extras.append(f"{name} {dollars(b)} against {dollars(a)} agreed")
            det, lum, appr = as_cents(_v(inv, "detention")), as_cents(_v(inv, "lumper")), _v(inv, "approval_number")
            if det:
                rule = _v(rc, "detention_terms") or ""
                needs = "approval" in rule.lower()
                extras.append(
                    f"detention {dollars(det)}"
                    + (
                        ", which the rate confirmation allows only with an approval number on the invoice, and there isn't one"
                        if needs and not appr
                        else f" (approval {appr})"
                        if appr
                        else ""
                    )
                )
            if lum:
                extras.append(f"lumper {dollars(lum)}, reimbursed only against a receipt")
            why = "; ".join(extras) if extras else "the lines don't explain the difference"
            add(
                "rate",
                "fail",
                f"{dollars(billed - agreed)} over the agreed rate",
                f"Billed {dollars(billed)} against an agreed {dollars(agreed)}. The difference: {why}.",
                _ref(inv, "total", *(k for k in ("detention", "lumper") if _v(inv, k)))
                + _ref(rc, "total_rate", "detention_terms"),
            )
        else:
            add(
                "rate",
                "warn",
                f"Billed {dollars(agreed - billed)} under the agreed rate",
                f"Billed {dollars(billed)} against an agreed {dollars(agreed)}. "
                "Worth a look before the carrier sends a second invoice.",
                _ref(inv, "total") + _ref(rc, "total_rate"),
            )

    if rc and inv:
        rc_car, inv_car = _v(rc, "carrier_name"), _v(inv, "carrier_name")
        rc_mc, inv_mc = _v(rc, "carrier_mc"), _v(inv, "carrier_mc")
        if inv_car and rc_car and not _same_name(inv_car, rc_car) or (rc_mc and inv_mc and rc_mc != inv_mc):
            add(
                "carrier",
                "fail",
                "Invoice is from a different carrier",
                f"The load was booked with {rc_car} ({rc_mc}); "
                f"the invoice is from {inv_car} ({inv_mc or 'no MC number'}). That can mean the "
                "load was re-brokered. Confirm who hauled it before paying anyone.",
                _ref(inv, "carrier_name", "carrier_mc") + _ref(rc, "carrier_name", "carrier_mc"),
            )
        elif rc_car:
            add(
                "carrier",
                "pass",
                f"Billed by {rc_car}",
                "The carrier and MC number on the invoice match the rate confirmation.",
                _ref(inv, "carrier_name") + _ref(rc, "carrier_name"),
            )
        remit = _v(inv, "remit_to")
        if remit and rc_car and not _starts_with_name(remit, rc_car):
            payee = remit.split(",")[0]
            add(
                "remit",
                "warn",
                f"Payable to {payee}, not the carrier",
                f"Confirm you have {payee}'s notice of assignment for {rc_car} before paying, "
                "so the money goes to the right party.",
                _ref(inv, "remit_to"),
            )

    if pod:
        signed, when = _v(pod, "receiver_signed"), _v(pod, "delivered_date")
        who = _v(pod, "receiver_name")
        if signed == "signed" and when:
            add(
                "pod_signed",
                "pass",
                f"Signed by {who or 'the receiver'} on {_day(when)}",
                "The proof of delivery is signed and dated.",
                _ref(pod, "receiver_signed", "delivered_date"),
            )
        elif signed is None and not pod.text_layer:
            pass  # not read yet; the review queue covers it
        else:
            add(
                "pod_signed",
                "fail",
                "The proof of delivery isn't signed" if signed != "signed" else "The proof of delivery has no date",
                "Get a signed, dated proof of delivery before paying.",
                _ref(pod, "receiver_signed", "delivered_date"),
            )

    if bol and pod:
        shipped, got = _v(bol, "pieces"), _v(pod, "pieces_received")
        exc = (_v(pod, "exceptions") or "").strip()
        clean = exc.lower() in ("", "none", "no", "n/a", "nil")
        if shipped and got and int(got) < int(shipped):
            add(
                "pieces",
                "fail",
                f"{int(shipped) - int(got)} pallets short",
                f"{got} received of {shipped} shipped"
                + (f' (the POD notes: "{exc}")' if not clean else "")
                + ". File an OS&D claim with the carrier, or agree a deduction, before paying.",
                _ref(pod, "pieces_received", "exceptions") + _ref(bol, "pieces"),
            )
        elif shipped and got and int(got) > int(shipped):
            add(
                "pieces",
                "warn",
                "More pallets received than shipped",
                f"{got} received of {shipped} shipped. Check the counts.",
                _ref(pod, "pieces_received") + _ref(bol, "pieces"),
            )
        elif shipped and got and not clean:
            add("pieces", "warn", "An exception was noted at delivery", f'The POD notes: "{exc}".', _ref(pod, "exceptions"))
        elif shipped and got:
            add(
                "pieces",
                "pass",
                f"{got} of {shipped} pallets delivered",
                "Nothing short, nothing damaged.",
                _ref(pod, "pieces_received") + _ref(bol, "pieces"),
            )

    if rc:
        notes, refs, bad = [], [], False
        pick, ship = _v(rc, "pickup_date"), _v(bol, "ship_date")
        if pick and ship and ship != pick:
            notes.append(f"shipped {_day(ship)}, booked for {_day(pick)}")
            refs += _ref(bol, "ship_date") + _ref(rc, "pickup_date")
        due, got = _v(rc, "delivery_date"), _v(pod, "delivered_date")
        if due and got and got > due:
            notes.append(f"delivered {_day(got)}, due {_day(due)}")
            refs += _ref(pod, "delivered_date") + _ref(rc, "delivery_date")
        billed_on = _v(inv, "invoice_date")
        if billed_on and got and billed_on < got:
            notes.append(f"invoiced {_day(billed_on)}, before delivery on {_day(got)}")
            refs += _ref(inv, "invoice_date") + _ref(pod, "delivered_date")
            bad = True
        if notes:
            add("dates", "fail" if bad else "warn", "Dates don't line up", "; ".join(notes).capitalize() + ".", refs)
        elif pick and (ship or got):
            add(
                "dates",
                "pass",
                "Dates line up",
                "Picked up and delivered on the dates booked, and invoiced after delivery.",
                _ref(rc, "pickup_date", "delivery_date"),
            )

    review = sum(1 for d in g.values() for f in d.fields if f.status == "needs_review")
    fails = [f for f in out if f.severity == "fail"]
    warns = [f for f in out if f.severity == "warn"]
    if fails:
        verdict, text = (
            "hold",
            f"Hold payment: {len(fails)} problem{'s' if len(fails) > 1 else ''}"
            + (f", {review} field{'s' if review > 1 else ''} to check" if review else ""),
        )
    elif warns or review:
        bits = ([f"{len(warns)} warning{'s' if len(warns) > 1 else ''}"] if warns else []) + (
            [f"{review} field{'s' if review > 1 else ''} to check"] if review else []
        )
        verdict, text = "review", "Check first: " + " and ".join(bits)
    else:
        verdict, text = "ready", f"Ready to pay {dollars(billed)}" if billed is not None else "Ready to pay"
    return LoadResult(
        load_number=load,
        documents={t: d.id for t, d in g.items()},
        findings=out,
        verdict=verdict,
        verdict_text=text,
        agreed=dollars(agreed) if agreed is not None else None,
        billed=dollars(billed) if billed is not None else None,
    )
