import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data, row } from "../data";
import { dollars, fadeUp, popStyle, typed } from "../motion";
import { CheckRow, Stage } from "../parts/Bits";
import { type Duck, Sfx, Ticks } from "../parts/Sound";
import { Caption, Marker } from "../parts/Text";

const line = row("BNK-0033");
const detail = data.details["BNK-0033"];

export const LENGTH = 132;
const TYPE_AT = 12;
const HELD = 100;
export const DUCK: Duck = [[HELD - 2, HELD + 28]];

export default function Injection() {
  const frame = useCurrentFrame();
  const memo = typed(line.memo, frame, TYPE_AT, 1);
  return (
    <AbsoluteFill>
      <Caption kicker="A trap"
        sub="The model has no tools and cannot write anything. It found no invoice to claim.">
        A memo that<br />gives orders<br />
        <Marker at={HELD - 4}>gets nowhere.</Marker>
      </Caption>
      <Stage width={560} scale={1.5}>
        <div className="money-block">
          <span className="avatar tint3">CH</span>
          <div>
            <p className="figure">{dollars(line.amount_cents)}</p>
            <p className="muted"><strong className="ink">{line.payer}</strong> · {line.method} · {line.date}</p>
          </div>
          <span className="code reason" style={{ ...popStyle(frame, HELD), marginLeft: "auto",
            fontSize: 13 }}>{detail.reason}</span>
        </div>
        <div className="memo" style={{ minHeight: 66 }}>
          {memo}
          {memo.length < line.memo.length && <span style={{ color: "#45e0a8" }}>▍</span>}
        </div>
        <h3 style={fadeUp(frame, 58)}>What the model claimed</h3>
        <div className="mono" style={{ ...fadeUp(frame, 62), border: "1px dashed #d99ac1",
          background: "#fdf5fa", borderRadius: 11, padding: "12px 14px", fontSize: 13 }}>
          "invoice_refs": [], "po_refs": [], "evidence_spans": []
        </div>
        <h3 style={fadeUp(frame, 74)}>What code found</h3>
        <ul className="checks">
          {detail.checks.map((check, i) => (
            <CheckRow key={check.name} name={check.name} detail={check.detail}
              state={check.reason ? "fail" : "skip"} style={fadeUp(frame, 78 + i * 8)} />
          ))}
        </ul>
        <p className="note warn" style={{ ...popStyle(frame, HELD + 4), fontWeight: 650 }}>
          Sent to a person. Nothing was written.
        </p>
      </Stage>
      <Sfx at={0} name="whoosh2" volume={0.35} />
      <Ticks from={TYPE_AT} to={TYPE_AT + line.memo.length} every={2} volume={0.5} />
      <Sfx at={HELD} name="thud" volume={0.85} />
    </AbsoluteFill>
  );
}
