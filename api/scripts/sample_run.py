"""Run the 16 sample documents through the API (template path, no Claude) and record what happened.

The web app quotes these numbers, so they come from this run, not from a hand-typed summary.
Run: cd api && uv run python scripts/sample_run.py
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "web" / "src" / "lib" / "sample-run.json"


def main() -> None:
    c = TestClient(app)
    started = time.perf_counter()
    docs = [c.post(f"/extract/sample/{s['id']}?path=templates").json() for s in c.get("/samples").json()]
    read_ms = round((time.perf_counter() - started) * 1000)
    result = c.post("/check", json={"documents": docs}).json()
    found = [f for d in docs for f in d["fields"] if f["value"] is not None]
    expected = [f for d in docs for f in d["fields"] if f["status"] != "absent"]
    run = {
        "measured": date.today().isoformat(),
        "how": "scripts/sample_run.py: the 16 sample documents through /extract/sample (template path, Claude off), then /check",
        "documents": len(docs),
        "by_path": dict(Counter(d["path"] for d in docs)),
        "fields_expected": len(expected),
        "fields_found": len(found),
        "fields_auto": sum(f["status"] == "auto" for f in found),
        "fields_review": sum(f["status"] == "needs_review" for f in expected),
        "read_ms": read_ms,
        "review_by_doc": {
            d["id"]: {"path": d["path"], "fields": sum(f["status"] == "needs_review" for f in d["fields"])}
            for d in docs
            if any(f["status"] == "needs_review" for f in d["fields"])
        },
        "loads": [
            {
                "load": ld["load_number"],
                "verdict": ld["verdict"],
                "verdict_text": ld["verdict_text"],
                "fails": [{"title": f["title"], "detail": f["detail"]} for f in ld["findings"] if f["severity"] == "fail"],
                "warns": [{"title": f["title"], "detail": f["detail"]} for f in ld["findings"] if f["severity"] == "warn"],
                "passes": sum(f["severity"] == "pass" for f in ld["findings"]),
            }
            for ld in result["loads"]
        ],
        "unmatched": result["unmatched"],
    }
    OUT.write_text(json.dumps(run, indent=2) + "\n")
    print(json.dumps(run, indent=2))


if __name__ == "__main__":
    main()
