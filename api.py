"""Local web API for the demo. It shows results and calls the same functions as the CLI.

No matching logic lives here. By default it answers only on this machine; a hosted
demo names its address in CLEARLINE_HOSTS (Render sets RENDER_EXTERNAL_HOSTNAME itself).

Run: uv run uvicorn api:app --host 127.0.0.1 --port 8000
"""

import json
import os
import sqlite3
import threading
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from clearline import erp, loaders
from clearline.audit import AuditLog, head_path, read, verify_chain
from clearline.cache import Cache
from clearline.customers import group, match
from clearline.extract import CACHE_DIR, Extractor
from clearline.models import BankTxn, Decision, Invoice
from clearline.pipeline import run
from clearline.resolve import CannotResolve, Memory, Resolution, resolve_exception
from config import ROOT
from evals.run_eval import evaluate, warning

NOT_RUN = "NOT_RUN"


class RunRequest(BaseModel):
    fresh: bool = False  # start from an unpaid ledger, keeping what was learned


class ResolveRequest(BaseModel):
    invoice_ids: list[str] = Field(min_length=1)
    customer_id: str


class Empty(BaseModel):
    pass


def money(cents: int) -> str:
    return f"{Decimal(cents) / 100:,.2f}"


def _line(txn: BankTxn) -> dict:
    return {"id": txn.id, "date": txn.date.isoformat(), "amount": money(txn.amount_cents),
            "amount_cents": txn.amount_cents, "payer": txn.payer_name, "memo": txn.memo,
            "method": txn.method}


def _invoice(invoice: Invoice, names: dict[str, str]) -> dict:
    return {"id": invoice.id, "customer_id": invoice.customer_id,
            "customer": names[invoice.customer_id], "amount": money(invoice.amount_cents),
            "amount_cents": invoice.amount_cents, "issue_date": invoice.issue_date.isoformat(),
            "status": invoice.status, "po": invoice.po}


def _from_decision(decision: Decision) -> dict:
    """The same shape as an audit record."""
    data = decision.model_dump(mode="json")
    candidate = data.pop("candidate") or {}
    return {**data, "invoice_ids": candidate.get("invoice_ids", []),
            "adjustment": candidate.get("adjustment"), "evidence": candidate.get("evidence", [])}


class Workspace:
    """One ledger, one audit log and one memory of corrections."""

    def __init__(
        self, db: Path, audit: Path, memory: Memory, make_extractor: Callable[[], Extractor],
    ) -> None:
        self.db, self.audit, self.memory = db, audit, memory
        self.make_extractor = make_extractor
        self.lock = threading.Lock()  # one writer at a time, even on a double click
        self.customers = loaders.load_customers()
        self.names = {c.id: c.name for c in self.customers}
        self.txns = {t.id: t for t in loaders.load_bank_txns()}

    @contextmanager
    def ledger(self) -> Iterator[sqlite3.Connection]:
        conn = erp.connect(self.db)
        try:
            erp.seed(conn, self.customers, loaders.load_invoices())
            yield conn
        finally:
            conn.close()

    def txn(self, txn_id: str) -> BankTxn:
        if txn_id not in self.txns:
            raise HTTPException(404, f"no bank line {txn_id}")
        return self.txns[txn_id]

    def results(self) -> dict[str, dict]:
        """What happened to each line. The ledger says what, the audit log says why."""
        records = read(self.audit) if self.audit.exists() else []
        by_key = {r["idem_key"]: r for r in records if r.get("idem_key")}
        with self.ledger() as conn:
            found = {
                row["bank_txn_id"]: by_key.get(row["idem_key"])
                for row in conn.execute("SELECT bank_txn_id, idem_key FROM decisions")
            }
            for row in conn.execute("SELECT detail_json FROM exceptions WHERE status = 'OPEN'"):
                decision = Decision.model_validate(json.loads(row["detail_json"]))
                found[decision.bank_txn_id] = _from_decision(decision)
        return {k: v for k, v in found.items() if v}

    def decisions(self) -> list[dict]:
        results = self.results()
        return [
            {**_line(txn),
             "outcome": (result := results.get(txn.id, {})).get("outcome", NOT_RUN),
             "tier": result.get("tier"), "reason": result.get("reason"),
             "invoice_ids": result.get("invoice_ids", [])}
            for txn in self.txns.values()
        ]

    def summary(self) -> dict:
        lines = self.decisions()
        outcomes = Counter(d["outcome"] for d in lines)
        with self.ledger() as conn:
            ledger = erp.counts(conn)
        ok, bad = verify_chain(self.audit) if self.audit.exists() else (True, None)
        records = len(self.audit.read_text().splitlines()) if self.audit.exists() else 0
        recorded = len(list(CACHE_DIR.glob("*.json"))) if CACHE_DIR.exists() else 0
        return {
            "lines": len(lines),
            "auto": outcomes["AUTO"], "human": outcomes["HUMAN"],
            "exceptions": outcomes["EXCEPTION"], "not_run": outcomes[NOT_RUN],
            "by_tier": Counter(str(d["tier"]) for d in lines if d["outcome"] == "AUTO"),
            "by_reason": Counter(d["reason"] for d in lines if d["outcome"] == "EXCEPTION"),
            "ledger": ledger,
            "audit": {"ok": ok, "bad_line": bad, "records": records},
            "model": {"mode": os.environ.get("LLM_MODE", "replay"),
                      "model_id": Cache(CACHE_DIR).recorded_model(),
                      "recorded_answers": recorded},
            "learned": {"aliases": sum(len(v) for v in self.memory.load_aliases().values()),
                        "rules": len(self.memory.load_rules())},
        }

    def detail(self, txn_id: str) -> dict:
        txn = self.txn(txn_id)
        result = self.results().get(txn_id, {"outcome": NOT_RUN})
        adjustment = result.get("adjustment")
        with self.ledger() as conn:
            invoices = [_invoice(i, self.names) for n in result.get("invoice_ids", [])
                        if (i := erp.get_invoice(conn, n))]
            options = self._options(conn, txn) if result["outcome"] == "EXCEPTION" else None
        return {
            "line": _line(txn),
            "outcome": result["outcome"],
            "tier": result.get("tier"),
            "reason": result.get("reason"),
            "checks": result.get("checks", []),
            "evidence": result.get("evidence", []),
            "claim": result.get("claim"),
            "model_id": result.get("model_id"),
            "prompt_version": result.get("prompt_version"),
            "idem_key": result.get("idem_key"),
            "invoice_ids": result.get("invoice_ids", []),
            "invoices": invoices,
            "adjustment": adjustment and
                {"kind": adjustment["kind"], "amount": money(adjustment["cents"])},
            "resolve": options,
        }

    def _options(self, conn: sqlite3.Connection, txn: BankTxn) -> dict:
        """What a person can choose from. The checks still run on whatever they pick."""
        payer = match(txn.payer_name, self.customers, self.memory.load_aliases())
        everyone = [c.id for c in self.customers]
        return {
            "suggested_customer_id": payer and payer.id,
            "customers": [
                {"id": c.id, "name": c.name,
                 "may_pay": [m.id for m in group(c, self.customers)]}
                for c in self.customers
            ],
            "open_invoices": [_invoice(i, self.names) for i in erp.open_invoices(conn, everyone)],
        }

    def run(self, fresh: bool) -> dict:
        with self.lock:
            if fresh:
                self.db.unlink(missing_ok=True)
            extractor = self.make_extractor()
            with self.ledger() as conn:
                before = erp.counts(conn)["decisions"]
                result = run(conn, list(self.txns.values()), self.customers,
                             self.memory.load_aliases(), AuditLog(self.audit), extractor,
                             self.memory.load_rules())
                new_writes = erp.counts(conn)["decisions"] - before
        stats = getattr(extractor, "stats", None)
        return {"new_writes": new_writes, "decided": len(result.decisions),
                "skipped": len(result.skipped), "model": stats and stats.model_dump()}

    def resolve(self, txn_id: str, choice: ResolveRequest) -> Resolution:
        txn = self.txn(txn_id)
        with self.lock, self.ledger() as conn:
            try:
                return resolve_exception(
                    conn, txn, choice.invoice_ids, choice.customer_id, self.customers,
                    AuditLog(self.audit), self.memory)
            except CannotResolve as error:
                raise HTTPException(409, str(error)) from error

    def reset(self) -> None:
        """Clean ledger and nothing learned. The old audit log is set aside, never erased."""
        with self.lock:
            if self.audit.exists():
                stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
                kept = self.audit.with_name(f"{self.audit.stem}.{stamp}.jsonl")
                self.audit.rename(kept)
                if head_path(self.audit).exists():  # the head travels with its log
                    head_path(self.audit).rename(head_path(kept))
            self.db.unlink(missing_ok=True)
            self.memory.forget()


def create_app(
    db: Path = ROOT / "erp.db", audit: Path = ROOT / "audit.jsonl", memory: Memory | None = None,
    make_extractor: Callable[[], Extractor] = Extractor.from_env,
    static: Path = ROOT / "web" / "dist",
) -> FastAPI:
    work = Workspace(db, audit, memory or Memory(), make_extractor)
    app = FastAPI(title="clear_Line")
    # Local only, unless a hosted demo names its own address (CLEARLINE_HOSTS=a.example,b.example).
    named = f'{os.environ.get("CLEARLINE_HOSTS", "")},{os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")}'
    extra = [h.strip() for h in named.split(",") if h.strip()]
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", *extra])

    @app.middleware("http")
    async def json_only(request: Request, call_next):
        # Another website cannot send JSON here without permission, so it cannot press buttons.
        kind = request.headers.get("content-type", "")
        if request.method == "POST" and not kind.startswith("application/json"):
            return JSONResponse({"detail": "send JSON"}, status_code=415)
        return await call_next(request)

    @app.get("/api/summary")
    def summary() -> dict:
        return work.summary()

    @app.get("/api/decisions")
    def decisions() -> list[dict]:
        return work.decisions()

    @app.get("/api/decisions/{txn_id}")
    def decision(txn_id: str) -> dict:
        return work.detail(txn_id)

    @app.get("/api/exceptions")
    def exceptions() -> list[dict]:
        return [d for d in work.decisions() if d["outcome"] == "EXCEPTION"]

    @app.post("/api/exceptions/{txn_id}/resolve")
    def resolve(txn_id: str, choice: ResolveRequest) -> Resolution:
        return work.resolve(txn_id, choice)

    @app.post("/api/run")
    def run_lines(request: RunRequest) -> dict:
        return work.run(request.fresh)

    @app.post("/api/reset")
    def reset(_: Empty) -> dict:
        work.reset()
        return {"ok": True}

    @app.get("/api/eval")
    def scores() -> dict:
        # Always replay: opening a page must never call the model.
        report = evaluate(lambda: Extractor(mode="replay"), memory=work.memory)
        rows = [{**s.model_dump(), "automation_rate": s.automation_rate} for s in report.scores]
        return {"model_id": report.model_id, "warning": warning(report), "scores": rows}

    if static.is_dir():
        app.mount("/", StaticFiles(directory=static, html=True), name="web")
    return app


app = create_app()
