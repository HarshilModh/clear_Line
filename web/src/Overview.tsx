import { ArrowRight, Play } from "lucide-react";
import type { Evaluation, Row, Summary } from "./api";
import { Automation } from "./Evaluation";
import { count, money, REASONS } from "./words";

function Metric({ label, value, note, tone }: {
  label: string;
  value: string | number;
  note: string;
  tone?: "good" | "warn";
}) {
  return (
    <article className="card metric">
      <h3>{label}</h3>
      <p className={tone ? `figure ${tone}-text` : "figure"}>{value}</p>
      <p className="muted small">{note}</p>
    </article>
  );
}

function Decided({ summary }: { summary: Summary }) {
  const rows: [string, number, string][] = [
    ["Tier 0 · exact reference", summary.by_tier["0"] ?? 0, ""],
    ["Tier 1 · rules", summary.by_tier["1"] ?? 0, ""],
    ["Tier 2 · model reads, code checks", summary.by_tier["2"] ?? 0, ""],
    ["Resolved by a person", summary.human, ""],
    ["Waiting for a person", summary.exceptions, "warn"],
  ];
  return (
    <section className="card">
      <div className="card-head">
        <h2>How lines were decided</h2>
        <span className="muted">{summary.lines} bank lines</span>
      </div>
      {rows.map(([label, count, tone]) => (
        <div key={label} className="bar-row wide">
          <span>{label}</span>
          <span className="track">
            <span className={`fill ${tone}`} style={{ width: `${(count / summary.lines) * 100}%` }} />
          </span>
          <span className="bar-value"><strong>{count}</strong></span>
        </div>
      ))}
    </section>
  );
}

export default function Overview({ summary, report, rows, busy, onRun, onExceptions }: {
  summary: Summary;
  report: Evaluation | null;
  rows: Row[];
  busy: boolean;
  onRun: () => void;
  onExceptions: () => void;
}) {
  const waiting = rows.filter((r) => r.outcome === "EXCEPTION");
  const held = waiting.reduce((sum, r) => sum + r.amount_cents, 0);
  const wrong = report?.scores.reduce((total, s) => total + s.wrong_auto.length, 0);
  const base = report?.scores.filter((s) => s.cases === "Labeled") ?? [];
  const best = base[base.length - 1];
  const reasons = Object.entries(summary.by_reason).sort((a, b) => b[1] - a[1]);
  const matched = Math.round((summary.auto / summary.lines) * 100);

  return (
    <>
      {summary.not_run === summary.lines && (
        <section className="card empty">
          <div>
            <h2>{summary.lines} bank lines are ready</h2>
            <p className="muted">
              Run them to match payments to open invoices. Anything that cannot be proven waits for
              a person.
            </p>
          </div>
          <button className="button primary" disabled={busy} onClick={onRun}>
            <Play size={14} aria-hidden="true" />
            Run
          </button>
        </section>
      )}

      <div className="metrics">
        <Metric label="Wrong auto-matches" value={wrong ?? "-"} tone="good"
          note={best ? `${best.traps_caught} of ${best.traps} traps sent to a person` : ""} />
        <Metric label="Matched automatically" value={summary.auto}
          note={summary.auto ? `${matched}% of all lines` : "nothing run yet"} />
        <Metric label="Waiting for a person" value={summary.exceptions}
          tone={summary.exceptions ? "warn" : undefined}
          note={`${money(held)} on hold, nothing written`} />
        <Metric label="Resolved by a person" value={summary.human}
          note={`Learned ${count(summary.learned.aliases, "name")} and ${count(summary.learned.rules, "rule")}`} />
      </div>

      <div className="two-up">
        <Decided summary={summary} />
        {report && <Automation report={report} />}
      </div>

      {reasons.length > 0 && (
        <section className="card flush">
          <div className="card-head">
            <h2>Why lines are waiting</h2>
            <button className="button ghost" onClick={onExceptions}>
              Open the queue <ArrowRight size={14} aria-hidden="true" />
            </button>
          </div>
          <table className="data">
            <tbody>
              {reasons.map(([code, lines]) => (
                <tr key={code}>
                  <td><span className="code">{code}</span></td>
                  <td>{REASONS[code]}</td>
                  <td className="right">{lines}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
