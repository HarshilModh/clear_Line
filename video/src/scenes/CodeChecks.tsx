import { Check } from "lucide-react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data, row } from "../data";
import { dollars, fadeUp, popStyle, ramp } from "../motion";
import { CheckRow, Stage } from "../parts/Bits";
import { Caption, Marker } from "../parts/Text";

const detail = data.details["BNK-0022"];
const line = row("BNK-0022");

export default function CodeChecks() {
  const frame = useCurrentFrame();
  const passed = detail.checks.filter((_, i) => frame >= 20 + i * 8).length;
  return (
    <AbsoluteFill>
      <Caption kicker="verify.check()"
        sub="The same checks for rules and for the model. Confidence comes from them, never from the model.">
        Code checks<br />
        <Marker at={26}>every claim.</Marker>
      </Caption>
      <Stage width={540} scale={1.5} style={{ gap: 8 }}>
        <div className="card-head" style={{ margin: 0 }}>
          <h2 className="mono">{line.id}</h2>
          <span className="muted">{passed} of {detail.checks.length} passed</span>
        </div>
        <ul className="checks">
          {detail.checks.map((check, i) => (
            <CheckRow key={check.name} name={check.name} detail={check.detail} state="pass"
              style={{ opacity: 0.18 + 0.82 * ramp(frame, 20 + i * 8, 28 + i * 8),
                padding: "4px 0" }} />
          ))}
        </ul>
        <div style={{ ...popStyle(frame, 96), display: "flex", alignItems: "center", gap: 10,
          background: "var(--good-soft)", color: "var(--good)", borderRadius: 11, padding: "12px 14px",
          fontWeight: 650 }}>
          <Check size={18} />
          Written to ledger
          <span className="mono">{detail.invoice_ids[0]}</span>
          <span className="right">{dollars(line.amount_cents)}</span>
        </div>
        <p className="fine mono" style={fadeUp(frame, 106)}>
          write key {String(detail.idem_key).slice(0, 24)}…
        </p>
      </Stage>
    </AbsoluteFill>
  );
}
