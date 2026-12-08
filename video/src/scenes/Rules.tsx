import { Check } from "lucide-react";
import { AbsoluteFill } from "remotion";
import { data, scores } from "../data";
import { dollars, fadeUp, popStyle, ramp, useFrame } from "../motion";
import { Stage } from "../parts/Bits";
import { type Duck, Sfx } from "../parts/Sound";
import { Caption, Marker } from "../parts/Text";

// Two real lines that never reached the model.
const exact = data.details["BNK-0013"];
const group = data.details["BNK-0015"];
const rulesOnly = scores.find((s) => !s.model_lines)!;

export const LENGTH = 141;
const REFS = 22;
const SUM = 36;
const SECOND = 50;
const CHIP_AT = (i: number) => 64 + i * 6;
const FOUND = 86;
const TOTAL = 100;
export const DUCK: Duck = [[FOUND - 2, FOUND + 24]];

/** The memo with each invoice reference marked, the way tier 0 finds them. */
function Marked({ memo, at }: { memo: string; at: number }) {
  const frame = useFrame();
  const parts = memo.split(/(INV\s?#?-?\d+)/i);
  return (
    <div className="memo">
      {parts.map((part, i) => {
        if (i % 2 === 0) return <span key={i}>{part}</span>;
        const p = ramp(frame, at + (i - 1) * 3, at + (i - 1) * 3 + 12) * 100;
        return (
          <span key={i} style={{ background: `linear-gradient(90deg, #45e0a8 ${p}%, transparent ${p}%)`,
            color: p > 50 ? "#04231a" : undefined }}>{part}</span>
        );
      })}
    </div>
  );
}

function Amount({ id, cents }: { id: string; cents: number }) {
  return (
    <span style={{ display: "inline-flex", gap: 6, alignItems: "baseline", border: "1px solid var(--line)",
      borderRadius: 8, padding: "4px 8px", background: "#fff" }}>
      <span className="mono small">{id}</span>
      <strong style={{ fontVariantNumeric: "tabular-nums" }}>{dollars(cents)}</strong>
    </span>
  );
}

export default function Rules() {
  const frame = useFrame();
  return (
    <AbsoluteFill>
      <Caption kicker="Tiers 0 and 1 · plain code"
        sub="Most payments match on plain rules, with no model call.">
        Rules go first.<br />
        The model is<br />
        <Marker at={TOTAL}>the last resort.</Marker>
      </Caption>
      <Stage width={610} scale={1.4} right={110} style={{ gap: 10 }}>
        <div style={{ ...fadeUp(frame, 6), display: "flex", flexDirection: "column", gap: 9 }}>
          <div className="card-head" style={{ margin: 0 }}>
            <span className="badge tier0">Tier 0 · invoice number in the memo</span>
            <span className="mono muted small">{exact.line.id}</span>
          </div>
          <Marked memo={exact.line.memo} at={REFS} />
          <div style={{ ...fadeUp(frame, SUM, 8), display: "flex", gap: 7, alignItems: "center",
            flexWrap: "wrap" }}>
            {exact.invoices.map((inv, i) => (
              <span key={inv.id} style={{ display: "contents" }}>
                {i > 0 && <span className="muted">+</span>}
                <Amount id={inv.id} cents={inv.amount_cents} />
              </span>
            ))}
            <span className="muted">=</span>
            <strong>{dollars(exact.line.amount_cents)}</strong>
            <span className="badge tier0" style={{ ...popStyle(frame, SUM + 6), marginLeft: "auto" }}>
              <Check size={13} />exact
            </span>
          </div>
        </div>

        <div style={{ height: 1, background: "var(--line)", margin: "6px 0", ...fadeUp(frame, SECOND) }} />

        <div style={{ ...fadeUp(frame, SECOND), display: "flex", flexDirection: "column", gap: 9 }}>
          <div className="card-head" style={{ margin: 0 }}>
            <span className="badge tier1">Tier 1 · rules</span>
            <span className="mono muted small">{group.line.id}</span>
          </div>
          <div className="memo" style={{ display: "flex" }}>
            {group.line.memo}
            <span style={{ marginLeft: "auto", color: "#8aa69b", fontSize: 12 }}>no invoice number</span>
          </div>
          <p className="muted small" style={{ margin: 0 }}>
            Tries every group of up to 4 open invoices for {group.line.payer}
          </p>
          <div style={{ display: "flex", gap: 7, alignItems: "center", flexWrap: "wrap" }}>
            {group.invoices.map((inv, i) => (
              <span key={inv.id} style={{ display: "contents" }}>
                {i > 0 && <span className="muted" style={popStyle(frame, CHIP_AT(i))}>+</span>}
                <span style={popStyle(frame, CHIP_AT(i))}><Amount id={inv.id} cents={inv.amount_cents} /></span>
              </span>
            ))}
          </div>
          <div style={{ ...fadeUp(frame, FOUND, 8), display: "flex", alignItems: "center", gap: 8 }}>
            <span className="muted">=</span>
            <strong>{dollars(group.line.amount_cents)}</strong>
            <span className="badge tier1" style={{ ...popStyle(frame, FOUND + 2), marginLeft: "auto" }}>
              <Check size={13} />the only group that fits
            </span>
          </div>
        </div>

        <p className="note good" style={{ ...popStyle(frame, TOTAL), fontWeight: 650, marginTop: 6 }}>
          {rulesOnly.correct_auto} of {rulesOnly.should_auto} payments matched by rules alone. No model calls.
        </p>
      </Stage>
      <Sfx at={0} name="whoosh" volume={0.35} />
      {exact.invoices.map((inv, i) => (
        <Sfx key={inv.id} at={REFS + i * 6} name={`bit${i + 1}` as "bit1"} volume={0.55} />
      ))}
      <Sfx at={SUM + 6} name="pop" volume={0.55} />
      {group.invoices.map((inv, i) => (
        <Sfx key={inv.id} at={CHIP_AT(i)} name={`tick${(i % 3) + 1}` as "tick1"} volume={0.55} />
      ))}
      <Sfx at={FOUND} name="chime" volume={0.75} />
      <Sfx at={TOTAL} name="pop" volume={0.5} />
    </AbsoluteFill>
  );
}
