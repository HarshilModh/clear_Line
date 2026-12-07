import type { ReactNode } from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { row } from "../data";
import { fadeUp, popStyle, ramp } from "../motion";
import { INK, Marker, MUTED } from "../parts/Text";

const MEMOS = ["BNK-0010", "BNK-0031", "BNK-0022"].map((id) => row(id).memo);

function Statement({ from, to, children }: { from: number; to: number; children: ReactNode }) {
  const frame = useCurrentFrame();
  const enter = ramp(frame, from, from + 14);
  const leave = to < 207 ? ramp(frame, to - 10, to) : 0;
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
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill>
      <Statement from={0} to={72}>
        <div style={BIG}>
          Money arrives.<br />
          <Marker at={16}>Which invoice</Marker> does it pay?
        </div>
        <div style={{ ...fadeUp(frame, 26), fontSize: 32, color: MUTED }}>
          Cash application: matching bank payments to open invoices.
        </div>
      </Statement>
      <Statement from={70} to={140}>
        <div style={BIG}>
          Bank memos are written <Marker at={86}>in a hurry.</Marker>
        </div>
        <div style={{ display: "flex", gap: 22 }}>
          {MEMOS.map((memo, i) => (
            <span
              key={memo}
              className="sheet mono"
              style={{ ...popStyle(frame, 88 + i * 7), fontSize: 28, padding: "20px 28px",
                borderRadius: 14 }}
            >
              {memo}
            </span>
          ))}
        </div>
      </Statement>
      <Statement from={138} to={207}>
        <div style={BIG}>
          A <Marker at={154} color="#ffcdc7">wrong match</Marker> costs far more<br />
          than asking a person.
        </div>
      </Statement>
    </AbsoluteFill>
  );
}
