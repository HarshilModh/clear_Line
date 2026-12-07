import json
from types import SimpleNamespace

import pytest

from clearline.extract import Extractor, build_payload
from clearline.loaders import load_bank_txns, load_customers, load_invoices

TXNS = load_bank_txns()
NAMES = [c.name for c in load_customers()]
MESSY = next(t for t in TXNS if t.memo.startswith("PAYMENT FOR INVOICE"))
GOOD = json.dumps({"invoice_refs": ["INV-1026"], "po_refs": [], "customer_hint": None,
                   "deduction_reason": None, "evidence_spans": ["INVOICE TEN TWENTY SIX"]})


class FakeClient:
    def __init__(self, text: str = GOOD, error: Exception | None = None) -> None:
        self.requests: list[dict] = []
        self.text, self.error = text, error
        self.interactions = self

    def create(self, **request):
        self.requests.append(request)
        if self.error:
            raise self.error
        return SimpleNamespace(output_text=self.text,
                               usage=SimpleNamespace(total_input_tokens=321))


def extractor(tmp_path, mode="live", client=None, model="test-model") -> Extractor:
    return Extractor(mode=mode, model_id=model, cache_dir=tmp_path, client=client or FakeClient())


def test_the_model_sees_three_fields_and_no_ledger_data():
    invoices = load_invoices()
    for txn in TXNS:
        payload = build_payload(txn, NAMES)
        assert set(payload) == {"memo", "payer_name", "customer_names"}
        sent = json.dumps({**payload, "memo": ""})
        assert "CUST-" not in sent
        assert not any(i.id in sent or (i.po and i.po in sent) for i in invoices)
        assert str(txn.amount_cents) not in sent and txn.id not in sent


def test_call_settings(tmp_path):
    client = FakeClient()
    result = extractor(tmp_path, client=client).extract(MESSY, NAMES)
    [request] = client.requests
    assert request["model"] == "test-model"
    assert request["store"] is False and request["timeout"] == 10
    assert request["generation_config"]["temperature"] == 0
    assert request["response_format"]["mime_type"] == "application/json"
    assert json.loads(request["input"]) == build_payload(MESSY, NAMES)
    assert result.claim.invoice_refs == ["INV-1026"] and result.input_tokens == 321


@pytest.mark.parametrize("client", [
    FakeClient(text="not json"),
    FakeClient(text='{"invoice_refs": "INV-1"}'),
    FakeClient(text=None),
    FakeClient(error=TimeoutError("slow")),
    FakeClient(error=RuntimeError("503")),
])
def test_any_problem_means_no_claim(tmp_path, client):
    run = extractor(tmp_path, mode="record", client=client)
    result = run.extract(MESSY, NAMES)
    assert result.claim is None and result.error and run.stats.failures == 1
    assert list(tmp_path.glob("*.json")) == []  # failures are never recorded


def test_errors_never_carry_the_key(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "sekret-value")
    client = FakeClient(error=RuntimeError("bad key sekret-value"))
    assert "sekret-value" not in extractor(tmp_path, client=client).extract(MESSY, NAMES).error


def test_record_then_replay_without_network_or_environment(tmp_path):
    extractor(tmp_path, mode="record").extract(MESSY, NAMES)
    offline = FakeClient(error=AssertionError("replay must not call"))
    replay = extractor(tmp_path, mode="replay", client=offline, model=None)
    result = replay.extract(MESSY, NAMES)
    assert result.cached and result.claim.invoice_refs == ["INV-1026"]
    assert replay.model_id == "test-model" and offline.requests == []
    assert replay.stats.cache_hits == 1 and replay.stats.average_input_tokens == 321


def test_replay_miss_is_a_failure_not_a_call(tmp_path):
    extractor(tmp_path, mode="record").extract(MESSY, NAMES)
    client = FakeClient()
    changed = MESSY.model_copy(update={"memo": MESSY.memo + " PLEASE"})
    assert extractor(tmp_path, mode="replay", client=client).extract(changed, NAMES).claim is None
    assert client.requests == []


def test_replay_with_nothing_recorded(tmp_path):
    empty = Extractor(mode="replay", cache_dir=tmp_path)
    assert empty.extract(MESSY, NAMES).claim is None


def test_unknown_mode_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        Extractor(mode="reply", cache_dir=tmp_path)
