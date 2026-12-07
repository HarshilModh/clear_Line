import { ArrowRight, Check, Play, UserRound } from "lucide-react";
import type { Evaluation, Row, Score, Summary } from "./api";
import { Avatar, count, money } from "./words";

const GATE = [
  "Quotes are really in the memo",
  "Invoice exists and is open",
  "Owed by this payer",
  "Amount adds up",
  "Only one reading fits",
  "Not applied before, under limit",
];

const percent = (score?: Score) => (score ? `${Math.round(score.automation_rate * 100)}%` : "-");

/** The four numbers that answer "can this be trusted, and is the model worth it?" */
function Proof({ report }: { report: Evaluation }) {
  const base = report.scores.filter((s) => s.cases === "Labeled");
  const [rules, model] = [base[0], base[base.length - 1]];
  const wrong = report.scores.reduce((total, s) => total + s.wrong_auto.length, 0);
  const stats = [
    ["Wrong auto-matches", String(wrong), "A hard test gate", wrong ? "bad" : "good"],
    ["Traps held for a person", `${model.traps_caught}/${model.traps}`,
      model.traps_caught === model.traps ? "None slipped through" : "Some slipped through", ""],
    ["Matched by rules alone", percent(rules), `${rules.correct_auto} of ${rules.should_auto} payments`, ""],
    ["Matched with the model", percent(model), `${model.correct_auto} of ${model.should_auto} payments`, ""],
  ];
  return (
    <section className="card proof" aria-label="Evaluation on labeled cases">
      {stats.map(([label, value, note, tone]) => (
        <div key={label}>
          <h3>{label}</h3>
          <p className={`figure ${tone}`}>{value}</p>
          <p className="muted small">{note}</p>
        </div>
      ))}
    </section>
  );
}

function Flow({ summary, rows, busy, onRun }: {
  summary: Summary;
  rows: Row[];
  busy: boolean;
  onRun: () => void;
}) {
  const sum = (list: Row[]) => list.reduce((total, r) => total + r.amount_cents, 0);
  const applied = rows.filter((r) => r.outcome === "AUTO" || r.outcome === "HUMAN");
  const held = rows.filter((r) => r.outcome === "EXCEPTION");
  const ran = summary.not_run < summary.lines;
  const shown = (n: number) => (ran ? n : "·");

  const sources = [
    ["tier0", "Exact reference", "Tier 0", summary.by_tier["0"] ?? 0],
    ["tier1", "Rules", "Tier 1", summary.by_tier["1"] ?? 0],
    ["tier2", "Model reads the memo", "Tier 2", summary.by_tier["2"] ?? 0],
  ] as const;
  const shares = [
    ...sources.map(([tone, label, , n]) => [tone, label, n] as const),
    ["person", "Resolved by a person", summary.human] as const,
    ["held", "Held", summary.exceptions] as const,
  ];

  return (
    <section className="card flow-card">
      <div className="card-head">
        <h2>How each payment is decided</h2>
        {ran ? (
          <span className="muted">{count(summary.lines, "bank line")}</span>
        ) : (
          <button className="button primary" disabled={busy} onClick={onRun}>
            <Play size={14} aria-hidden="true" />
            Run {summary.lines} bank lines
          </button>
        )}
      </div>

      <div className="flow">
        <div className="stage">
          <h3>Money in</h3>
          <div className="node tall">
            <p className="figure">{summary.lines}</p>
            <p className="muted small">payments</p>
            <p className="amount">{money(sum(rows))}</p>
          </div>
        </div>

        <div className="stage">
          <h3>1. Something proposes</h3>
          {sources.map(([tone, label, tier, n]) => (
            <div key={tone} className={`node source ${tone}`}>
              <div>
                <p className="strong">{label}</p>
                <p className="muted small">{tier}</p>
              </div>
              <p className="mid">{shown(n)}</p>
            </div>
          ))}
        </div>

        <div className="stage">
          <h3>2. Code checks it</h3>
          <div className="node gate">
            <p className="mono gate-name">verify.check()</p>
            <ul>
              {GATE.map((line) => (
                <li key={line}>
                  <Check size={13} aria-hidden="true" />
                  {line}
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="stage">
          <h3>3. Apply or escalate</h3>
          <div className="node result applied">
            <p className="strong">
              <Check size={15} aria-hidden="true" /> Written to ledger
            </p>
            <p className="figure">{shown(applied.length)}</p>
            <p className="amount">{money(sum(applied))}</p>
          </div>
          <div className="node result waiting">
            <p className="strong">
              <UserRound size={15} aria-hidden="true" /> Held for a person
            </p>
            <p className="figure">{shown(held.length)}</p>
            <p className="amount">{money(sum(held))}</p>
          </div>
        </div>
      </div>

      {ran && (
        <>
          <div className="share" role="img" aria-label="Share of bank lines by how they were decided">
            {shares.filter(([, , n]) => n > 0).map(([tone, label, n]) => (
              <span key={tone} className={tone} style={{ flexGrow: n }} title={`${label}: ${n}`} />
            ))}
          </div>
          <ul className="legend">
            {shares.map(([tone, label, n]) => (
              <li key={tone}>
                <span className={`swatch ${tone}`} />
                {label} <strong>{n}</strong>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function NeedsYou({ rows, summary, onExceptions }: {
  rows: Row[];
  summary: Summary;
  onExceptions: (id?: string) => void;
}) {
  const held = rows.filter((r) => r.outcome === "EXCEPTION");
  if (held.length === 0) return null;
  const largest = [...held].sort((a, b) => b.amount_cents - a.amount_cents).slice(0, 5);
  return (
    <section className="card flush">
      <div className="card-head">
        <div>
          <h2>Needs a person</h2>
          <p className="muted small">
            Largest first. Learned {count(summary.learned.aliases, "name")} and{" "}
            {count(summary.learned.rules, "rule")} from corrections.
          </p>
        </div>
        <button className="button" onClick={() => onExceptions()}>
          All {held.length} <ArrowRight size={14} aria-hidden="true" />
        </button>
      </div>
      <ul className="needs">
        {largest.map((row) => (
          <li key={row.id}>
            <button onClick={() => onExceptions(row.id)}>
              <Avatar name={row.payer} />
              <span className="grow">
                <span className="strong block">{row.payer}</span>
                <span className="muted small block">{row.memo}</span>
              </span>
              <span className="code reason">{row.reason}</span>
              <span className="strong money-cell">{money(row.amount_cents)}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function Overview({ summary, report, rows, busy, onRun, onExceptions }: {
  summary: Summary;
  report: Evaluation | null;
  rows: Row[];
  busy: boolean;
  onRun: () => void;
  onExceptions: (id?: string) => void;
}) {
  return (
    <>
      {report && <Proof report={report} />}
      {report?.warning && <p className="note warn">{report.warning}</p>}
      <Flow summary={summary} rows={rows} busy={busy} onRun={onRun} />
      <NeedsYou rows={rows} summary={summary} onExceptions={onExceptions} />
    </>
  );
}
