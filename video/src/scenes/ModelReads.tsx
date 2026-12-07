import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data, row } from "../data";
import { dollars, fadeUp, popStyle, ramp, typed } from "../motion";
import { Stage } from "../parts/Bits";
import { Caption, Marker } from "../parts/Text";

const line = row("BNK-0022");
const claim = data.details["BNK-0022"].claim;
const list = (values: string[]) => `[${values.map((v) => `"${v}"`).join(", ")}]`;

const REPLY = `{
  "invoice_refs": ${list(claim.invoice_refs)},
  "po_refs": ${list(claim.po_refs)},
  "customer_hint": null,
  "deduction_reason": null,
  "evidence_spans": ${list(claim.evidence_spans)}
}`;

export default function ModelReads() {
  const frame = useCurrentFrame();
  const quote = claim.evidence_spans[0];
  const [before, after] = line.memo.split(quote);
  const mark = ramp(frame, 122, 142);
  const reply = typed(REPLY, frame, 62, 2.4);
  return (
    <AbsoluteFill>
      <Caption kicker="Tier 2 · the model"
        sub="It gets three things to read. No amounts, no invoices, no account numbers.">
        A memo in words.<br />
        The model <Marker at={22}>only reads.</Marker>
      </Caption>
      <Stage width={560} scale={1.5}>
        <div className="money-block" style={fadeUp(frame, 6)}>
          <span className="avatar tint2">DD</span>
          <div>
            <p className="figure">{dollars(line.amount_cents)}</p>
            <p className="muted"><strong className="ink">{line.payer}</strong> · {line.method} · {line.date}</p>
          </div>
        </div>
        <div className="memo" style={fadeUp(frame, 12)}>
          {before}
          <span style={{ background: `linear-gradient(90deg, #45e0a8 ${mark * 100}%, transparent ${mark * 100}%)`,
            color: mark > 0.5 ? "#04231a" : undefined, borderRadius: 3 }}>{quote}</span>
          {after}
        </div>
        <h3 style={fadeUp(frame, 28)}>Sent to the model</h3>
        <div style={{ display: "flex", gap: 8 }}>
          {["The memo", "The payer name", "12 customer names"].map((label, i) => (
            <span key={label} className="code" style={{ ...popStyle(frame, 34 + i * 6), fontSize: 13,
              padding: "6px 12px" }}>{label}</span>
          ))}
        </div>
        <h3 style={fadeUp(frame, 54)}>What it claims <span className="tag">not yet trusted</span></h3>
        <pre className="claim mono" style={{ ...fadeUp(frame, 56), margin: 0, height: 170,
          border: "1px dashed #d99ac1", background: "#fdf5fa", borderRadius: 11, padding: "12px 14px",
          fontSize: 13, lineHeight: 1.55, whiteSpace: "pre-wrap", display: "block" }}>
          {reply}
          {reply.length < REPLY.length && frame > 62 && <span style={{ color: "#c0428e" }}>▍</span>}
        </pre>
        <p className="fine mono" style={fadeUp(frame, 130)}>
          {data.summary.model.model_id} · prompt extract_v1 · recorded answer
        </p>
      </Stage>
    </AbsoluteFill>
  );
}
