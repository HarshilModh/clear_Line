import { AbsoluteFill, useCurrentFrame } from "remotion";
import { rows } from "../data";
import { fadeUp, glide, pop, ramp } from "../motion";
import Logo, { Wordmark } from "../parts/Logo";
import { MUTED } from "../parts/Text";

const PICKED = ["BNK-0022", "BNK-0010", "BNK-0031", "BNK-0001", "BNK-0004", "BNK-0024",
  "BNK-0027", "BNK-0009", "BNK-0033", "BNK-0005"];
const FROM = [[-640, -330], [560, -370], [-700, 60], [660, 20], [-480, 340], [470, 330],
  [-110, -420], [90, 420], [-820, -140], [790, -170]];

/** Real memos gather and become the mark. */
export default function Reveal() {
  const frame = useCurrentFrame();
  const apart = 1 - ramp(frame, 46, 70, glide);
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
      {PICKED.map((id, i) => {
        const p = ramp(frame, 6 + i * 2, 44 + i, glide);
        const [x, y] = FROM[i];
        return (
          <span key={id} className="sheet mono" style={{ position: "absolute", whiteSpace: "nowrap",
            fontSize: 24, padding: "14px 20px", borderRadius: 12,
            transform: `translate(${x * (1 - p)}px, ${y * (1 - p) - 40}px) scale(${1 - 0.75 * p})`,
            opacity: ramp(frame, i, i + 10) * (1 - ramp(p, 0.72, 1)) }}>
            {rows.find((r) => r.id === id)!.memo}
          </span>
        );
      })}
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 36,
        transform: "translateY(-10px)" }}>
        <div style={{ transform: `scale(${0.4 + 0.6 * pop(frame, 36)})`,
          opacity: ramp(frame, 36, 44),
          filter: "drop-shadow(0 34px 44px rgba(18,184,134,0.35))" }}>
          <Logo size={250} apart={apart} drawn={ramp(frame, 40, 64)} filled={ramp(frame, 56, 72)} />
        </div>
        <div style={fadeUp(frame, 70)}><Wordmark size={110} /></div>
        <div style={{ ...fadeUp(frame, 80), fontSize: 34, color: MUTED, marginTop: -14 }}>
          A cash application agent that checks before it writes
        </div>
      </div>
    </AbsoluteFill>
  );
}
