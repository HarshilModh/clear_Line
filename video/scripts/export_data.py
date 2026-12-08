"""Write src/data.json from a real run of the project, on throwaway copies of its state.

Run from the repository root: uv run --offline python video/scripts/export_data.py
"""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from api import create_app  # noqa: E402
from clearline.audit import verify_chain  # noqa: E402
from clearline.extract import Extractor  # noqa: E402
from clearline.resolve import Memory  # noqa: E402

LINES = ["BNK-0001", "BNK-0013", "BNK-0015", "BNK-0022", "BNK-0024", "BNK-0031", "BNK-0033"]


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        memory = Memory(aliases=tmp / "aliases.json", rules=tmp / "rules.json",
                        cases=tmp / "learned.json")
        memory.forget()
        audit = tmp / "audit.jsonl"
        app = create_app(tmp / "erp.db", audit, memory,
                         lambda: Extractor(mode="replay"), static=tmp / "none")
        web = TestClient(app, base_url="http://127.0.0.1")
        get = lambda path: web.get(f"/api/{path}").raise_for_status().json()
        post = lambda path, body: web.post(f"/api/{path}", json=body).raise_for_status().json()

        data = {"before": get("summary"), "evaluation": get("eval")}
        data["firstRun"] = post("run", {"fresh": False})
        data["summary"] = get("summary")
        data["rows"] = get("decisions")
        data["details"] = {i: get(f"decisions/{i}") for i in LINES}
        data["rerun"] = post("run", {"fresh": False})

        records = [json.loads(line) for line in audit.read_text().splitlines()]
        data["audit"] = [
            {k: r.get(k) for k in ("bank_txn_id", "outcome", "tier", "reason", "hash", "prev_hash")}
            for r in records[:4]
        ]
        # Change one word in a copy of the log and ask the real checker where it breaks.
        records[2]["outcome"] = "AUTO" if records[2]["outcome"] != "AUTO" else "EXCEPTION"
        forged = tmp / "forged.jsonl"
        forged.write_text("".join(json.dumps(r) + "\n" for r in records))
        data["forgedBreaksAt"] = verify_chain(forged)[1]

        data["resolution"] = post("exceptions/BNK-0031/resolve",
                                  {"invoice_ids": ["INV-1041"], "customer_id": "CUST-008"})
        post("run", {"fresh": True})
        data["learned"] = get("decisions/BNK-0031")

    out = ROOT / "video" / "src" / "data.json"
    out.write_text(json.dumps(data, indent=1) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
