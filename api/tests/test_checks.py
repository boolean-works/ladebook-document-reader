"""Cross-document checks on the sample set: every planted problem is found, and the clean load raises nothing."""

import pytest

from app.checks import check, distance
from app.extract import empty as empty_doc
from app.extract import extract_pdf
from app.models import PageSize
from app.pdftext import read_pdf
from app.samples import DIR, samples


@pytest.fixture(scope="module")
def docs():
    out = []
    for s in samples():
        if s.media == "pdf":
            d = extract_pdf(s.id, s.file, read_pdf((DIR / s.file).read_bytes()), s.doc_type, s.id)
        else:
            d = empty_doc(s.id, s.file, s.doc_type, "image", [PageSize(width=1000, height=1240)], s.id, "photo")
        out.append(d)
    return out


def by_load(result):
    return {ld.load_number: ld for ld in result.loads}


def checks(ld) -> dict[str, str]:
    return {f.check: f.severity for f in ld.findings}


def set_field(doc, key, value, status="corrected"):
    f = next(f for f in doc.fields if f.key == key)
    f.value, f.status = value, status


def test_clean_load_is_ready_with_every_check_passing(docs) -> None:
    ld = by_load(check(docs))["ATL-24811"]
    assert ld.verdict == "ready" and ld.verdict_text == "Ready to pay $2,060.00"
    assert set(checks(ld).values()) == {"pass"}
    assert set(checks(ld)) == {"complete", "load_numbers", "bol_numbers", "rate", "carrier", "pod_signed", "pieces", "dates"}


def test_invoice_over_the_rate_is_held(docs) -> None:
    ld = by_load(check(docs))["ATL-24817"]
    fails = [f for f in ld.findings if f.severity == "fail"]
    assert ld.verdict == "hold" and [f.check for f in fails] == ["rate"]
    assert fails[0].title == "$175.00 over the agreed rate"
    assert "detention $175.00" in fails[0].detail and "approval number" in fails[0].detail
    assert {"doc_id": "inv-24817", "key": "detention"} in fails[0].refs


def test_short_pallets_are_held(docs) -> None:
    ld = by_load(check(docs))["ATL-24823"]
    assert ld.verdict == "hold" and checks(ld)["pieces"] == "fail"
    f = next(f for f in ld.findings if f.check == "pieces")
    assert f.title == "2 pallets short" and "OS&D claim" in f.detail
    assert "fields to check" in ld.verdict_text  # the label-only invoice still needs its read checked


def test_typo_factor_and_unread_photo(docs) -> None:
    r = check(docs)
    ld = by_load(r)["ATL-24829"]
    assert checks(ld)["load_numbers"] == "warn" and checks(ld)["remit"] == "warn" and checks(ld)["complete"] == "warn"
    assert "ATL-24892" in next(f.title for f in ld.findings if f.check == "load_numbers")
    assert r.unmatched == ["pod-24829"]


def test_typing_in_the_photo_files_it_under_its_load(docs) -> None:
    photo = next(d for d in docs if d.id == "pod-24829").model_copy(deep=True)
    for key, value in [
        ("load_number", "ATL-24829"),
        ("bol_number", "BOL-660266"),
        ("delivered_date", "2027-03-04"),
        ("pieces_received", "18"),
        ("exceptions", "None"),
        ("receiver_name", "R. Whitfield"),
        ("receiver_signed", "signed"),
    ]:
        set_field(photo, key, value)
    rest = [d for d in docs if d.id != "pod-24829"]
    r = check([*rest, photo])
    ld = by_load(r)["ATL-24829"]
    assert (
        r.unmatched == []
        and checks(ld)["complete"] == "pass"
        and checks(ld)["pieces"] == "pass"
        and checks(ld)["pod_signed"] == "pass"
    )
    assert ld.verdict == "review"  # the typo and the factoring company still want a look


def test_unsigned_pod_mismatched_bol_and_early_invoice(docs) -> None:
    pod = next(d for d in docs if d.id == "pod-24811").model_copy(deep=True)
    inv = next(d for d in docs if d.id == "inv-24811").model_copy(deep=True)
    set_field(pod, "receiver_signed", "not signed")
    set_field(pod, "bol_number", "BOL-999999")
    set_field(inv, "invoice_date", "2027-03-01")
    rest = [d for d in docs if d.id not in ("pod-24811", "inv-24811")]
    ld = by_load(check([*rest, pod, inv]))["ATL-24811"]
    assert checks(ld)["pod_signed"] == "fail" and checks(ld)["bol_numbers"] == "fail" and checks(ld)["dates"] == "fail"
    assert "before delivery" in next(f.detail for f in ld.findings if f.check == "dates")


def test_a_near_miss_load_number_needs_the_carrier_to_agree(docs) -> None:
    inv = next(d for d in docs if d.id == "inv-24829").model_copy(deep=True)
    set_field(inv, "carrier_name", "Someone Else Trucking")
    rest = [d for d in docs if d.id != "inv-24829"]
    assert "inv-24829" in check([*rest, inv]).unmatched


def test_different_carrier_on_the_invoice_fails(docs) -> None:
    inv = next(d for d in docs if d.id == "inv-24811").model_copy(deep=True)
    set_field(inv, "carrier_mc", "MC 9999999")
    rest = [d for d in docs if d.id != "inv-24811"]
    ld = by_load(check([*rest, inv]))["ATL-24811"]
    assert checks(ld)["carrier"] == "fail" and "re-brokered" in next(f.detail for f in ld.findings if f.check == "carrier")


def test_distance_counts_a_swap_as_one() -> None:
    assert distance("ATL-24829", "ATL-24892") == 1
    assert distance("ATL-24829", "ATL-24829") == 0
    assert distance("ATL-24829", "ATL-25930") == 4
