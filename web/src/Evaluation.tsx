import type { Evaluation, Score } from "./api";

function Bar({ score }: { score: Score }) {
  const percent = Math.round(score.automation_rate * 100);
  return (
    <div className="bar-row" title={`${score.correct_auto} of ${score.should_auto} lines`}>
      <span>{score.mode}</span>
      <span className="track">
        <span className="fill" style={{ width: `${percent}%` }} />
      </span>
      <span className="bar-value">
        <strong>{percent}%</strong> <small>{score.correct_auto}/{score.should_auto}</small>
      </span>
    </div>
  );
}

export function Automation({ report }: { report: Evaluation }) {
  const base = report.scores.filter((s) => s.cases === "Labeled");
  return (
    <section className="card">
      <div className="card-head">
        <h2>When is the model worth it?</h2>
        <span className="muted">Payments that should match and did</span>
      </div>
      {base.map((s) => (
        <Bar key={s.mode} score={s} />
      ))}
      <p className="muted small">
        {base[base.length - 1].lines} labeled lines of synthetic data. Model:{" "}
        {report.model_id ?? "none"}.
      </p>
      {report.warning && <p className="note warn">{report.warning}</p>}
    </section>
  );
}

export default function EvaluationPage({ report }: { report: Evaluation }) {
  return (
    <>
      <Automation report={report} />
      <section className="card flush">
        <div className="card-head">
          <h2>All measures</h2>
          <span className="muted">The same cases, with and without the model</span>
        </div>
        <div className="scroll">
          <table className="data numbers">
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
                  <td className={s.wrong_auto.length ? "bad-text" : "good-text"}>
                    {s.wrong_auto.length}
                  </td>
                  <td>{s.traps ? `${s.traps_caught}/${s.traps}` : "-"}</td>
                  <td>{s.correct_auto}/{s.should_auto}</td>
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
    </>
  );
}
