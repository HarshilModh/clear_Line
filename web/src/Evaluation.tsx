import type { Evaluation, Score } from "./api";

function Mode({ score, model }: { score: Score; model: string | null }) {
  const percent = Math.round(score.automation_rate * 100);
  const facts = [
    ["Wrong auto-matches", score.wrong_auto.length],
    ["Traps held", `${score.traps_caught}/${score.traps}`],
    ["Right reason code", `${score.right_reason}/${score.traps}`],
    ["Lines sent to the model", score.model_lines],
  ];
  return (
    <section className="card mode">
      <div className="card-head">
        <h2>{score.mode}</h2>
        <span className="muted small">{score.model_lines ? model : "no model calls"}</span>
      </div>
      <p className="figure">{percent}%</p>
      <p className="muted small">
        {score.correct_auto} of {score.should_auto} payments that should match, did
      </p>
      <span className="track">
        <span className="fill" style={{ width: `${percent}%` }} />
      </span>
      <dl>
        {facts.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

export default function EvaluationPage({ report }: { report: Evaluation }) {
  const base = report.scores.filter((s) => s.cases === "Labeled");
  return (
    <>
      <div className="two-up">
        {base.map((s) => (
          <Mode key={s.mode} score={s} model={report.model_id} />
        ))}
      </div>
      {report.warning && <p className="note warn">{report.warning}</p>}
      <section className="card flush">
        <div className="card-head">
          <h2>All measures</h2>
          <span className="muted">The same synthetic cases, with and without the model</span>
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
