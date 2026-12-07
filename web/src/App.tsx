import { X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, type Evaluation, type Row, type Summary } from "./api";
import DetailPanel from "./Detail";
import EvaluationPage from "./Evaluation";
import Lines, { type Filter } from "./Lines";
import Overview from "./Overview";
import Shell, { PAGES, type Page } from "./Shell";

const SUBTITLES: Record<Page, string> = {
  overview:
    "The model never makes a match. It reads memos, code checks every claim, and anything unverified goes to a person.",
  lines: "Every incoming payment and what happened to it. Open one to see its checks.",
  exceptions: "Payments that could not be proven. Nothing was written for any of them.",
  evaluation: "Scored on labeled cases. One wrong auto-match fails the test suite.",
};

export default function App() {
  const [page, setPage] = useState<Page>("overview");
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

  useEffect(() => {
    const close = (event: KeyboardEvent) => event.key === "Escape" && setSelected(null);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);

  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(() => setMessage(""), 7000);
    return () => clearTimeout(timer);
  }, [message]);

  async function act(work: () => Promise<string>) {
    setBusy(true);
    setConfirmReset(false);
    setMessage("");
    try {
      const said = await work();
      await refresh();
      setMessage(said);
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

  const waiting = rows.filter((r) => r.outcome === "EXCEPTION");
  const showsLines = page === "lines" || page === "exceptions";

  return (
    <Shell
      page={page}
      onNavigate={(next) => {
        setPage(next);
        setSelected(null);
      }}
      waiting={waiting.length}
      summary={summary}
      busy={busy}
      confirmReset={confirmReset}
      onRun={run}
      onReset={reset}
      onBlurReset={() => setConfirmReset(false)}
    >
      <div className={showsLines && selected ? "page with-drawer" : "page"}>
        <div className="page-head">
          <h1>{PAGES[page].label}</h1>
          <p className="muted">{SUBTITLES[page]}</p>
        </div>
        {problem && <p className="note warn" role="alert">{problem}</p>}
        {!summary && !problem && <p className="blank">Loading</p>}

        {page === "overview" && summary && (
          <Overview
            summary={summary}
            report={report}
            rows={rows}
            busy={busy}
            onRun={() => void run(false)}
            onExceptions={() => setPage("exceptions")}
          />
        )}
        {page === "lines" && (
          <Lines title="Bank lines" rows={rows} filter={filter} onFilter={setFilter}
            selected={selected} onSelect={setSelected} />
        )}
        {page === "exceptions" && (
          <Lines title="Exception queue" rows={waiting} selected={selected} onSelect={setSelected} />
        )}
        {page === "evaluation" && report && <EvaluationPage report={report} />}
      </div>

      {showsLines && selected && (
        <DetailPanel
          id={selected}
          version={version}
          onClose={() => setSelected(null)}
          onChanged={() => void refresh()}
        />
      )}

      {message && (
        <div className="toast" role="status">
          <span>{message}</span>
          <button aria-label="Dismiss" onClick={() => setMessage("")}>
            <X size={14} />
          </button>
        </div>
      )}
    </Shell>
  );
}
