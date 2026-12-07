import { useCallback, useEffect, useState } from "react";
import { api, type Evaluation, type Row, type Summary } from "./api";
import DetailPanel from "./Detail";
import Overview from "./Overview";
import { Badge } from "./words";

type Tab = "overview" | "lines" | "exceptions";
type Filter = "all" | "model" | "auto";

function Lines({ rows, selected, onSelect }: {
  rows: Row[];
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  if (rows.length === 0) return <section className="panel">Nothing here yet.</section>;
  return (
    <section className="panel scroll">
      <table className="lines">
        <thead>
          <tr>
            <th>Line</th>
            <th>Payer and memo</th>
            <th className="right">Amount</th>
            <th>Result</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={row.id}
              className={row.id === selected ? "selected" : ""}
              onClick={() => onSelect(row.id)}
            >
              <td>
                <button className="link mono">{row.id}</button>
              </td>
              <td>
                <div>{row.payer}</div>
                <div className="muted">{row.memo}</div>
              </td>
              <td className="right">{row.amount}</td>
              <td>
                <Badge outcome={row.outcome} tier={row.tier} reason={row.reason} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export default function App() {
  const [tab, setTab] = useState<Tab>("overview");
  const [filter, setFilter] = useState<Filter>("all");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [rows, setRows] = useState<Row[]>([]);
  const [report, setReport] = useState<Evaluation | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const [message, setMessage] = useState("");
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const [s, d, e] = await Promise.all([api.summary(), api.decisions(), api.evaluation()]);
      setSummary(s);
      setRows(d);
      setReport(e);
      setVersion((v) => v + 1);
      setProblem("");
    } catch (error) {
      setProblem(`Cannot reach the server. ${(error as Error).message}`);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function act(work: () => Promise<string>) {
    setBusy(true);
    setConfirmReset(false);
    try {
      setMessage(await work());
      await refresh();
    } catch (error) {
      setProblem((error as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const run = (fresh: boolean) =>
    act(async () => {
      const r = await api.run(fresh);
      const skipped = r.skipped ? ` ${r.skipped} lines skipped as already applied.` : "";
      return `${fresh ? "Fresh ledger. " : ""}${r.new_writes} new ledger writes.${skipped}`;
    });

  const reset = () => {
    if (!confirmReset) return setConfirmReset(true);
    void act(async () => {
      await api.reset();
      setSelected(null);
      return "Reset. Clean ledger and nothing learned.";
    });
  };

  const exceptions = rows.filter((r) => r.outcome === "EXCEPTION");
  const shown =
    tab === "exceptions"
      ? exceptions
      : rows.filter((r) =>
          filter === "model" ? r.tier === 2 : filter === "auto" ? r.outcome === "AUTO" : true,
        );

  return (
    <main>
      <header>
        <div>
          <h1>clear_Line</h1>
          <p className="muted">
            The model never makes a match. It reads memos, code checks every claim, and anything
            unverified goes to a person.
          </p>
        </div>
        <div className="actions">
          <button className="primary" disabled={busy} onClick={() => run(false)}>
            Run
          </button>
          <button disabled={busy} onClick={() => run(true)}>
            Run on fresh ledger
          </button>
          <button disabled={busy} onClick={reset} onBlur={() => setConfirmReset(false)}>
            {confirmReset ? "Click again to reset" : "Reset demo"}
          </button>
        </div>
      </header>

      {summary && (
        <div className="chips">
          <span className="chip">
            {summary.model.mode === "replay" ? "Offline replay" : summary.model.mode} ·{" "}
            {summary.model.recorded_answers
              ? `${summary.model.recorded_answers} recorded ${summary.model.model_id} answers`
              : "no recorded model answers"}
          </span>
          <span className={summary.audit.ok ? "chip good-text" : "chip bad-text"}>
            {summary.audit.ok
              ? `✓ Audit chain intact · ${summary.audit.records} records`
              : `✗ Audit chain broken at record ${summary.audit.bad_line}`}
          </span>
          <span className="chip">{summary.ledger.decisions} payments in the ledger</span>
        </div>
      )}

      {message && <p className="success" role="status">{message}</p>}
      {problem && <p className="alert" role="alert">{problem}</p>}

      <nav>
        {(["overview", "lines", "exceptions"] as Tab[]).map((name) => (
          <button
            key={name}
            className={tab === name ? "tab on" : "tab"}
            onClick={() => setTab(name)}
          >
            {name === "overview" ? "Overview" : name === "lines" ? "Bank lines" : "Exceptions"}
            {name === "exceptions" && exceptions.length > 0 && ` (${exceptions.length})`}
          </button>
        ))}
      </nav>

      {tab === "overview" && summary && <Overview summary={summary} report={report} />}
      {tab !== "overview" && (
        <>
          {tab === "lines" && (
            <div className="filters">
              {(["all", "auto", "model"] as Filter[]).map((name) => (
                <button
                  key={name}
                  className={filter === name ? "chip on" : "chip"}
                  onClick={() => setFilter(name)}
                >
                  {name === "all" ? "All" : name === "auto" ? "Matched" : "Matched with the model"}
                </button>
              ))}
            </div>
          )}
          <div className={selected ? "split" : ""}>
            <Lines rows={shown} selected={selected} onSelect={setSelected} />
            {selected && (
              <DetailPanel id={selected} version={version} onChanged={() => void refresh()} />
            )}
          </div>
        </>
      )}
    </main>
  );
}
