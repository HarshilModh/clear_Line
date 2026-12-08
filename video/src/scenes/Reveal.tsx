import { AbsoluteFill } from "remotion";
import { rows } from "../data";
import { fadeUp, glide, pop, ramp, useFrame } from "../motion";
import Logo, { Wordmark } from "../parts/Logo";
import { type Duck, Sfx } from "../parts/Sound";
import { MUTED } from "../parts/Text";

const PICKED = ["BNK-0022", "BNK-0010", "BNK-0031", "BNK-0001", "BNK-0004", "BNK-0024",
  "BNK-0027", "BNK-0009", "BNK-0033", "BNK-0005"];
const FROM = [[-640, -330], [560, -370], [-700, 60], [660, 20], [-480, 340], [470, 330],
  [-110, -420], [90, 420], [-820, -140], [790, -170]];

export const HOLD = 36;
export const LENGTH = 108;
const LOGO = 36;
const CLOSED = 70;
export const DUCK: Duck = [[CLOSED - 4, CLOSED + 26]];

/** Real memos gather and become the mark. */
export default function Reveal() {
  const frame = useFrame();
  const apart = 1 - ramp(frame, CLOSED - 24, CLOSED, glide);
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
        <div style={{ transform: `scale(${0.4 + 0.6 * pop(frame, LOGO)})`,
          opacity: ramp(frame, LOGO, LOGO + 8),
          filter: "drop-shadow(0 34px 44px rgba(18,184,134,0.35))" }}>
          <Logo size={250} apart={apart} drawn={ramp(frame, 40, 64)} filled={ramp(frame, 56, 72)} />
        </div>
        <div style={fadeUp(frame, CLOSED)}><Wordmark size={110} /></div>
        <div style={{ ...fadeUp(frame, 80), fontSize: 34, color: MUTED, marginTop: -14 }}>
          A cash application agent that checks before it writes
        </div>
      </div>
      <Sfx at={2} name="whoosh2" volume={0.5} />
      <Sfx at={LOGO} name="pop" volume={0.6} />
      <Sfx at={CLOSED - 3} name="chime" volume={0.8} />
    </AbsoluteFill>
  );
}
