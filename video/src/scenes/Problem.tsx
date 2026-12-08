import type { ReactNode } from "react";
import { AbsoluteFill } from "remotion";
import { row } from "../data";
import { fadeUp, popStyle, ramp, useFrame } from "../motion";
import { type Duck, Sfx } from "../parts/Sound";
import { INK, Marker, MUTED } from "../parts/Text";

const MEMOS = ["BNK-0010", "BNK-0031", "BNK-0022"].map((id) => row(id).memo);

export const HOLD = 18;
export const LENGTH = 168;
const [ONE, TWO, THREE] = [[0, 60], [58, 116], [114, LENGTH]] as const;
const MEMO_AT = TWO[0] + 14;
const WRONG = THREE[0] + 14;
export const DUCK: Duck = [[WRONG - 2, WRONG + 26]];

function Statement({ from, to, children }: { from: number; to: number; children: ReactNode }) {
  const frame = useFrame();
  const enter = ramp(frame, from, from + 14);
  const leave = to < LENGTH ? ramp(frame, to - 10, to) : 0;
  if (enter === 0 || leave === 1) return null;
  return (
    <AbsoluteFill
      style={{
        alignItems: "center", justifyContent: "center", gap: 44, textAlign: "center", color: INK,
        opacity: enter * (1 - leave),
        filter: `blur(${(1 - enter) * 12 + leave * 12}px)`,
        transform: `translateY(${(1 - enter) * 24 - leave * 24}px)`,
      }}
    >
      {children}
    </AbsoluteFill>
  );
}

const BIG = { fontSize: 96, fontWeight: 740, letterSpacing: "-0.042em", lineHeight: 1.16 } as const;

export default function Problem() {
  const frame = useFrame();
  return (
    <AbsoluteFill>
      <Statement from={ONE[0]} to={ONE[1]}>
        <div style={BIG}>
          Money arrives.<br />
          <Marker at={14}>Which invoice</Marker> does it pay?
        </div>
        <div style={{ ...fadeUp(frame, 24), fontSize: 32, color: MUTED }}>
          Cash application: matching bank payments to open invoices.
        </div>
      </Statement>
      <Statement from={TWO[0]} to={TWO[1]}>
        <div style={BIG}>
          Bank memos are written <Marker at={MEMO_AT - 2}>in a hurry.</Marker>
        </div>
        <div style={{ display: "flex", gap: 22 }}>
          {MEMOS.map((memo, i) => (
            <span
              key={memo}
              className="sheet mono"
              style={{ ...popStyle(frame, MEMO_AT + i * 7), fontSize: 28, padding: "20px 28px",
                borderRadius: 14 }}
            >
              {memo}
            </span>
          ))}
        </div>
      </Statement>
      <Statement from={THREE[0]} to={THREE[1]}>
        <div style={BIG}>
          A <Marker at={WRONG} color="#ffcdc7">wrong match</Marker> costs far more<br />
          than asking a person.
        </div>
      </Statement>
      <Sfx at={TWO[0] - 8} name="whoosh" volume={0.45} />
      {MEMOS.map((memo, i) => <Sfx key={memo} at={MEMO_AT + i * 7} name="pop" volume={0.5} />)}
      <Sfx at={THREE[0] - 8} name="whoosh2" volume={0.45} />
      <Sfx at={WRONG} name="thud" volume={0.8} />
    </AbsoluteFill>
  );
}
