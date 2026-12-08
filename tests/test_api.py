import pytest
from fastapi.testclient import TestClient

from api import create_app
from clearline.audit import verify_chain
from clearline.resolve import Memory
from tests.fakes import FakeExtractor


class Web:
    def __init__(self, folder):
        self.audit = folder / "audit.jsonl"
        self.memory = Memory(aliases=folder / "aliases.json", rules=folder / "rules.json",
                             cases=folder / "learned.json")
        self.memory.forget()
        app = create_app(folder / "erp.db", self.audit, self.memory, FakeExtractor,
                         static=folder / "no-build")
        self.client = TestClient(app, base_url="http://127.0.0.1")
        self.folder = folder

    def get(self, path):
        response = self.client.get(f"/api/{path}")
        assert response.status_code == 200, response.text
        return response.json()

    def post(self, path, body=None):
        return self.client.post(f"/api/{path}", json=body or {})

    def line(self, txn_id):
        return self.get(f"decisions/{txn_id}")


@pytest.fixture
def web(tmp_path):
    return Web(tmp_path)


def test_nothing_is_decided_until_a_run(web):
    summary = web.get("summary")
    assert (summary["lines"], summary["not_run"], summary["auto"]) == (34, 34, 0)
    assert web.get("exceptions") == []


def test_a_run_shows_matches_and_exceptions_and_a_rerun_writes_nothing(web):
    first = web.post("run").json()
    summary = web.get("summary")
    assert first["new_writes"] == summary["auto"] > 0
    assert summary["auto"] + summary["exceptions"] == 34
    assert summary["audit"]["ok"]
    again = web.post("run").json()
    assert (again["new_writes"], again["skipped"]) == (0, first["new_writes"])
    assert web.get("summary")["auto"] == first["new_writes"]


def test_a_model_match_shows_its_evidence_and_checks(web):
    web.post("run")
    detail = web.line("BNK-0022")
    assert (detail["outcome"], detail["tier"]) == ("AUTO", 2)
    assert detail["evidence"] == ["INVOICE TEN TWENTY SIX"]
    assert detail["claim"]["invoice_refs"] == ["INV-1026"]
    assert detail["checks"] and all(c["passed"] for c in detail["checks"])
    assert detail["invoices"][0]["id"] == "INV-1026" and detail["resolve"] is None


def test_a_refusal_says_why_and_what_the_model_claimed(web):
    web.post("run")
    detail = web.line("BNK-0032")
    assert (detail["outcome"], detail["reason"]) == ("EXCEPTION", "MODEL_UNVERIFIED")
    assert detail["claim"]["invoice_refs"] == ["INV-9999"]
    assert any(not c["passed"] for c in detail["checks"])


def test_resolve_then_fresh_run_matches_by_rule(web):
    web.post("run")
    options = web.line("BNK-0031")["resolve"]
    assert options["suggested_customer_id"] is None
    choice = {"invoice_ids": ["INV-1041"], "customer_id": "CUST-008"}
    answer = web.post("exceptions/BNK-0031/resolve", choice)
    assert answer.status_code == 200 and answer.json()["learned_alias"] == "GPB PAYABLES"
    assert web.line("BNK-0031")["outcome"] == "HUMAN"

    web.post("run", {"fresh": True})
    detail = web.line("BNK-0031")
    assert (detail["outcome"], detail["tier"], detail["claim"]) == ("AUTO", 1, None)
    assert web.get("summary")["learned"]["aliases"] == 1


def test_a_wrong_choice_is_refused(web):
    web.post("run")
    choice = {"invoice_ids": ["INV-1001"], "customer_id": "CUST-008"}
    answer = web.post("exceptions/BNK-0031/resolve", choice)
    assert answer.status_code == 409 and "belongs_to_payer" in answer.json()["detail"]
    assert web.line("BNK-0031")["outcome"] == "EXCEPTION"


def test_reset_forgets_and_keeps_the_old_audit_log(web):
    web.post("run")
    web.post("exceptions/BNK-0031/resolve",
             {"invoice_ids": ["INV-1041"], "customer_id": "CUST-008"})
    assert web.post("reset").status_code == 200
    summary = web.get("summary")
    assert summary["not_run"] == 34 and summary["learned"] == {"aliases": 0, "rules": 0}
    assert not web.audit.exists() and len(list(web.folder.glob("audit.*.jsonl"))) == 1
    [kept] = web.folder.glob("audit.*.jsonl")
    assert verify_chain(kept) == (True, None)  # its head file moved with it


def test_an_edited_audit_log_is_reported(web):
    web.post("run")
    web.audit.write_text(web.audit.read_text().replace('"tier":0', '"tier":1', 1))
    audit = web.get("summary")["audit"]
    assert not audit["ok"] and audit["bad_line"] >= 1


def test_the_eval_is_served(web):
    report = web.get("eval")
    rules = next(s for s in report["scores"] if s["mode"] == "Rules only")
    assert (rules["wrong_auto"], rules["traps_caught"]) == ([], 9)


def test_bad_requests(web):
    assert web.client.get("/api/decisions/BNK-9999").status_code == 404
    assert web.client.post("/api/reset").status_code == 415  # a form on another site
    assert web.client.get("/api/summary", headers={"host": "evil.example"}).status_code == 400
    assert web.post("exceptions/BNK-0031/resolve",
                    {"invoice_ids": [], "customer_id": "CUST-008"}).status_code == 422


def test_only_named_hosts_are_served(tmp_path, monkeypatch):
    def status(host: str) -> int:
        app = create_app(tmp_path / "erp.db", tmp_path / "audit.jsonl", Memory(
            aliases=tmp_path / "a.json", rules=tmp_path / "r.json", cases=tmp_path / "c.json"),
            FakeExtractor, static=tmp_path / "no-build")
        return TestClient(app, base_url=f"http://{host}").get("/api/summary").status_code

    assert status("demo.example.com") == 400
    monkeypatch.setenv("CLEARLINE_HOSTS", "demo.example.com")
    assert status("demo.example.com") == 200 and status("other.example.com") == 400
