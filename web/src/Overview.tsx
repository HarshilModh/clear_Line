import type { Evaluation, Score, Summary } from "./api";
import { REASONS } from "./words";

function Tile({ label, value, note }: { label: string; value: string | number; note?: string }) {
  return (
    <div className="tile">
      <div className="tile-label">{label}</div>
      <div className="tile-value">{value}</div>
      {note && <div className="tile-note">{note}</div>}
    </div>
  );
}

function Bar({ score }: { score: Score }) {
  const percent = Math.round(score.automation_rate * 100);
  return (
    <div className="bar-row" title={`${score.correct_auto} of ${score.should_auto} lines`}>
      <span>{score.mode}</span>
      <span className="track">
        <span className="fill" style={{ width: `${percent}%` }} />
      </span>
      <strong>
        {percent}% <small>({score.correct_auto} of {score.should_auto})</small>
      </strong>
    </div>
  );
}

function EvalPanel({ report }: { report: Evaluation }) {
  const base = report.scores.filter((s) => s.cases === "Labeled");
  const best = base[base.length - 1];
  const wrong = report.scores.reduce((total, s) => total + s.wrong_auto.length, 0);
  return (
    <section className="panel">
      <h2>Evaluation</h2>
      <p className="muted">
        {best.lines} labeled lines of synthetic data. Model: {report.model_id ?? "none"}.
      </p>
      {report.warning && <p className="alert">{report.warning}</p>}
      <div className="headline">
        <div>
          <div className={wrong === 0 ? "hero good-text" : "hero bad-text"}>{wrong}</div>
          <div>wrong auto-matches</div>
          <div className="muted">
            {best.traps_caught} of {best.traps} traps sent to a person
          </div>
        </div>
        <div className="bars">
          <div className="muted">Payments that should match and did</div>
          {base.map((s) => (
            <Bar key={s.mode} score={s} />
          ))}
        </div>
      </div>
      <div className="scroll">
        <table className="numbers">
          <thead>
            <tr>
              <th>Cases</th>
              <th>Mode</th>
              <th>Wrong auto</th>
              <th>Traps caught</th>
              <th>Automation</th>
              <th>Right reason</th>
              <th>Model lines</th>
              <th>API calls</th>
              <th>Cache hits</th>
              <th>Input tokens</th>
            </tr>
          </thead>
          <tbody>
            {report.scores.map((s) => (
              <tr key={s.cases + s.mode}>
                <td>{s.cases}</td>
                <td>{s.mode}</td>
                <td>{s.wrong_auto.length}</td>
                <td>{s.traps ? `${s.traps_caught}/${s.traps}` : "-"}</td>
                <td>
                  {s.correct_auto}/{s.should_auto}
                </td>
                <td>{s.traps ? `${s.right_reason}/${s.traps}` : "-"}</td>
                <td>{s.model_lines}</td>
                <td>{s.api_calls}</td>
                <td>{s.cache_hits}</td>
                <td>{Math.round(s.average_input_tokens)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default function Overview({ summary, report }: {
  summary: Summary;
  report: Evaluation | null;
}) {
  const tiers = ["0", "1", "2"].map((t) => `tier ${t}: ${summary.by_tier[t] ?? 0}`).join(" · ");
  const reasons = Object.entries(summary.by_reason).sort((a, b) => b[1] - a[1]);
  return (
    <>
      <div className="tiles">
        <Tile label="Bank lines" value={summary.lines}
          note={summary.not_run ? `${summary.not_run} not run yet` : "all processed"} />
        <Tile label="Matched automatically" value={summary.auto} note={tiers} />
        <Tile label="Waiting for a person" value={summary.exceptions} />
        <Tile label="Resolved by a person" value={summary.human}
          note={`learned: ${summary.learned.aliases} names, ${summary.learned.rules} rules`} />
      </div>
      {report && <EvalPanel report={report} />}
      {reasons.length > 0 && (
        <section className="panel">
          <h2>Why lines are waiting</h2>
          <table>
            <tbody>
              {reasons.map(([code, count]) => (
                <tr key={code}>
                  <td className="mono">{code}</td>
                  <td>{REASONS[code]}</td>
                  <td className="right">{count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
