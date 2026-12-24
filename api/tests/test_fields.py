import pytest

from app.fields import as_cents, normalise


@pytest.mark.parametrize(
    ("kind", "raw", "value", "ok", "tidied"),
    [
        ("date", "03/04/2027", "2027-03-04", True, False),
        ("date", "3/4/27", "2027-03-04", True, True),
        ("date", "Mar 4, 2027", "2027-03-04", True, True),
        ("date", "02/30/2027", None, False, False),
        ("money", "$1,850.00", "1850.00", True, False),
        ("money", "1850", "1850.00", True, True),
        ("money", "$1,85O.00", None, False, False),
        ("int", "38,400", "38400", True, False),
        ("int", "24 pallets", "24", True, False),
        ("time", "05:40", "05:40", True, False),
        ("time", "3:47 PM", "15:47", True, True),
        ("load", "atl-24811", "ATL-24811", True, False),
        ("load", "MC", None, False, False),
        ("mc", "MC 9412207", "MC 9412207", True, False),
        ("mc", "9418841", "MC 9418841", True, True),
        ("signature", "Signed electronically by D. Okafor 03/02/2027", "signed", True, False),
        ("signature", "Shipper", "not signed", True, False),
    ],
)
def test_normalise(kind: str, raw: str, value: str | None, ok: bool, tidied: bool) -> None:
    v, o, t, _ = normalise(kind, raw)
    assert (v, o, t) == (value, ok, tidied)


def test_blank_and_underscores_are_not_found() -> None:
    assert normalise("text", "   ")[0] is None
    assert normalise("text", "________")[3] == "Not found"


def test_cents() -> None:
    assert as_cents("1765.00") == 176500
    assert as_cents("-12.5") == -1250
    assert as_cents(None) is None
