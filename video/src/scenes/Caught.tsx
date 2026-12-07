import { Check, X } from "lucide-react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data, row } from "../data";
import { dollars, fadeUp, popStyle, ramp } from "../motion";
import { CheckRow, Stage } from "../parts/Bits";
import { Caption, Marker } from "../parts/Text";

const line = row("BNK-0024");
const detail = data.details["BNK-0024"];
const quotes = detail.claim.evidence_spans;
// The model's failed check first, then what the rules alone had found.
const failed = detail.checks.filter((c) => !c.passed).reverse();

export default function Caught() {
  const frame = useCurrentFrame();
  const [before, after] = line.memo.split(quotes[0]);
  const mark = ramp(frame, 36, 54);
  return (
    <AbsoluteFill>
      <Caption kicker="From the real recorded answers"
        sub="It quoted the payer's name as if the memo said it. It does not.">
        The model slipped.<br />
        <Marker at={100}>Code caught it.</Marker>
      </Caption>
      <Stage width={560} scale={1.5}>
        <div className="money-block">
          <span className="avatar tint1">HT</span>
          <div>
            <p className="figure">{dollars(line.amount_cents)}</p>
            <p className="muted"><strong className="ink">{line.payer}</strong> · {line.method} · {line.date}</p>
          </div>
        </div>
        <div className="memo">
          {before}
          <span style={{ background: `linear-gradient(90deg, #45e0a8 ${mark * 100}%, transparent ${mark * 100}%)`,
            color: mark > 0.5 ? "#04231a" : undefined }}>{quotes[0]}</span>
          {after}
        </div>
        <h3 style={fadeUp(frame, 26)}>The model says it quoted</h3>
        {quotes.map((quote, i) => {
          const real = line.memo.includes(quote);
          const at = 40 + i * 30;
          return (
            <div key={quote} style={{ ...fadeUp(frame, 28 + i * 6), display: "flex",
              alignItems: "center", gap: 10, border: "1px solid var(--line)", borderRadius: 11,
              padding: "10px 14px" }}>
              <span className="mono">“{quote}”</span>
              <span className={`badge ${real ? "tier0" : ""}`} style={{ ...popStyle(frame, at),
                marginLeft: "auto",
                ...(real ? {} : { background: "var(--bad-soft)", color: "var(--bad)" }) }}>
                {real ? <Check size={13} /> : <X size={13} />}
                {real ? "in the memo" : "not in the memo"}
              </span>
            </div>
          );
        })}
        <h3 style={fadeUp(frame, 88)}>So the claim is refused</h3>
        <ul className="checks">
          {failed.map((check, i) => (
            <CheckRow key={check.name} name={check.name} detail={check.detail} state="fail"
              style={fadeUp(frame, 92 + i * 10)} />
          ))}
        </ul>
        <p className="note warn" style={{ ...popStyle(frame, 118), fontWeight: 650 }}>
          Held for a person: {detail.reason}. Nothing was written.
        </p>
      </Stage>
    </AbsoluteFill>
  );
}
