import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data, scores } from "../data";
import { fadeUp, glide, ramp } from "../motion";
import { Marker, MUTED, Title } from "../parts/Text";

export default function Results() {
  const frame = useCurrentFrame();
  const grow = ramp(frame, 28, 100, glide);
  return (
    <AbsoluteFill>
      <Title>
        <Marker at={22}>0 wrong auto-matches.</Marker> With the model or without it.
      </Title>
      <AbsoluteFill style={{ flexDirection: "row", alignItems: "center", justifyContent: "center",
        gap: 56, paddingTop: 70 }}>
        {scores.map((score, i) => {
          const percent = score.automation_rate * 100 * grow;
          const facts = [
            ["Wrong auto-matches", score.wrong_auto.length],
            ["Traps held", `${score.traps_caught}/${score.traps}`],
            ["Right reason code", `${score.right_reason}/${score.traps}`],
            ["Lines sent to the model", score.model_lines],
          ];
          return (
            <section key={score.mode} className="sheet mode" style={{ ...fadeUp(frame, 10 + i * 10),
              width: 470, padding: 28, zoom: 1.6 }}>
              <div className="card-head">
                <h2>{score.mode}</h2>
                <span className="muted small">{score.model_lines ? data.evaluation.model_id : "no model calls"}</span>
              </div>
              <p className="figure" style={{ fontSize: 76 }}>{Math.round(percent)}%</p>
              <p className="muted small">
                {Math.round(score.correct_auto * grow)} of {score.should_auto} payments that should match, did
              </p>
              <span className="track">
                <span className="fill" style={{ width: `${percent}%` }} />
              </span>
              <dl>
                {facts.map(([label, value], row) => (
                  <div key={label} style={fadeUp(frame, 60 + i * 8 + row * 7, 8)}>
                    <dt>{label}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
            </section>
          );
        })}
      </AbsoluteFill>
      <div style={{ ...fadeUp(frame, 100), position: "absolute", bottom: 58, left: 0, right: 0,
        textAlign: "center", fontSize: 26, color: MUTED }}>
        {scores[0].lines} labeled bank lines of synthetic data, written alongside the rules. Not a measure of real world accuracy.
      </div>
    </AbsoluteFill>
  );
}
