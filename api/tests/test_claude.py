"""The Claude path can't run without a key, so it's checked against responses built from the SDK's own BetaMessage
type: a record_document tool call, no tool call, and a refusal. Every value Claude returns is re-checked by code."""

from types import SimpleNamespace

import anthropic
import pytest
from anthropic.types.beta import BetaMessage

from app import claude
from app.models import PageSize
from app.pdftext import read_pdf
from app.samples import DIR


def message(content: list[dict], stop: str = "tool_use") -> BetaMessage:
    return BetaMessage.model_validate(
        {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-5-5",
            "content": content,
            "stop_reason": stop,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }
    )


def tool_call(fields: list[dict], doc_type: str = "carrier_invoice", items: list[dict] | None = None) -> dict:
    return {
        "type": "tool_use",
        "id": "toolu_1",
        "name": "record_document",
        "input": {"doc_type": doc_type, "fields": fields, "line_items": items or []},
    }


class Fake:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls: list[dict] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.calls.append(kwargs)
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")


def f(key, value, quote=None, page=1):
    return {"key": key, "value": value, "quote": quote, "page": page}


INVOICE = [
    f("invoice_number", "CMT-2207", "CMT-2207"),
    f("invoice_date", "03/04/2027", "03/04/2027"),
    f("carrier_name", "Cobalt Mule Trucking", "Cobalt Mule Trucking"),
    f("carrier_mc", "MC 9415530", "MC 9415530"),
    f("load_number", "ATL-24817", "ATL-24817"),
    f("linehaul", "$1,425.00", "$1,425.00"),
    f("fuel_surcharge", "$165.00", "$165.00"),
    f("detention", "$175.00", "$175.00"),
    f("lumper", None),
    f("approval_number", None),
    f("total", "$1,765.00", "$1,765.00"),
    f("remit_to", "Cobalt Mule Trucking, Chattanooga, TN 37406", "Cobalt Mule Trucking, Chattanooga, TN 37406"),
    f("terms", "Net 30", "Net 30"),
]


def test_tool_is_strict_and_the_request_is_shaped_right(key, monkeypatch) -> None:
    fake = Fake(message([tool_call(INVOICE)]))
    monkeypatch.setattr(claude, "_client", fake)
    data = (DIR / "inv-24817.pdf").read_bytes()
    pages = read_pdf(data)
    doc = claude.read(data, "application/pdf", "inv", pages, [PageSize(width=612, height=792)], None)
    call = fake.calls[0]
    assert call["model"] == "claude-opus-5-5" and call["output_config"] == {"effort": "low"} and call["fallbacks"] == "default"
    assert "tool_choice" not in call  # Opus 5.5 rejects a forced tool choice
    assert call["tools"][0]["strict"] is True
    content = call["messages"][0]["content"]
    assert content[0]["type"] == "document" and content[0]["source"]["media_type"] == "application/pdf"

    def closed(schema):
        if schema.get("type") == "object":
            assert schema["additionalProperties"] is False and set(schema["required"]) == set(schema["properties"])
            for p in schema["properties"].values():
                closed(p)
        if schema.get("type") == "array":
            closed(schema["items"])

    closed(claude.TOOL["input_schema"])
    v = {x.key: x for x in doc.fields}
    assert doc.path == "claude" and v["total"].value == "1765.00" and v["detention"].value == "175.00"
    assert v["total"].confidence == 0.97 and v["total"].box is not None and v["total"].status == "auto"
    assert "Equals linehaul" in v["total"].reasons[-1]
    assert v["lumper"].status == "absent"


def test_quotes_not_on_the_page_lose_confidence(key, monkeypatch) -> None:
    fields = [dict(x) for x in INVOICE]
    fields[4] = f("load_number", "ATL-24871", "ATL-24871")  # a misread: not what's printed
    monkeypatch.setattr(claude, "_client", Fake(message([tool_call(fields)])))
    data = (DIR / "inv-24817.pdf").read_bytes()
    doc = claude.read(data, "application/pdf", "inv", read_pdf(data), [PageSize(width=612, height=792)], None)
    load = next(x for x in doc.fields if x.key == "load_number")
    assert load.status == "needs_review" and load.confidence < 0.9 and "wasn't found" in load.reasons[1]


def test_photo_reads_always_go_to_review(key, monkeypatch) -> None:
    pod = [
        f("load_number", "ATL-24829", "ATL-24829"),
        f("bol_number", "BOL-660266", "BOL-660266"),
        f("delivered_date", "03/04/2027", "03/04/2027"),
        f("delivered_time", "15:47", "15:47"),
        f("consignee_name", "Fennimore & Teal Home", "FENNIMORE & TEAL HOME"),
        f("pieces_received", "18", "18"),
        f("exceptions", "none", "none"),
        f("receiver_name", "R. Whitfield", "R. Whitfield"),
        f("receiver_signed", "signed", None),
    ]
    fake = Fake(message([tool_call(pod, "proof_of_delivery")]))
    monkeypatch.setattr(claude, "_client", fake)
    data = (DIR / "pod-24829.jpg").read_bytes()
    doc = claude.read(data, "image/jpeg", "pod", [], [PageSize(width=1000, height=1240)], "proof_of_delivery")
    assert fake.calls[0]["messages"][0]["content"][0]["type"] == "image"
    assert doc.media == "image" and all(x.status == "needs_review" for x in doc.fields if x.value)
    assert next(x for x in doc.fields if x.key == "receiver_signed").value == "signed"
    assert "No text layer" in next(x for x in doc.fields if x.key == "pieces_received").reasons[1]


def test_no_tool_call_gets_one_reprompt_then_gives_up(key, monkeypatch) -> None:
    text = {"type": "text", "text": "Here are the fields..."}
    fake = Fake(message([text], "end_turn"), message([tool_call(INVOICE)]))
    monkeypatch.setattr(claude, "_client", fake)
    data = (DIR / "inv-24817.pdf").read_bytes()
    assert claude.read(data, "application/pdf", "inv", read_pdf(data), [], None) is not None
    assert len(fake.calls) == 2 and fake.calls[1]["messages"][-1]["content"].startswith("Please record")
    monkeypatch.setattr(claude, "_client", Fake(message([text], "end_turn"), message([text], "end_turn")))
    assert claude.read(data, "application/pdf", "inv", read_pdf(data), [], None) is None
    monkeypatch.setattr(claude, "_client", Fake(message([text], "refusal")))
    assert claude.read(data, "application/pdf", "inv", read_pdf(data), [], None) is None


def test_api_errors_fall_back_to_templates(key, monkeypatch, client) -> None:
    import httpx

    err = anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))
    monkeypatch.setattr(claude, "_client", Fake(err))
    data = (DIR / "inv-24817.pdf").read_bytes()
    d = client.post("/extract", files={"file": ("i.pdf", data, "application/pdf")}, data={"path": "claude"}).json()
    assert d["path"] == "templates"
