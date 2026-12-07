import type { CSSProperties, ReactNode } from "react";
import { useCurrentFrame } from "remotion";
import { fadeUp, ramp } from "../motion";

export const INK = "#0d1714";
export const MUTED = "#61706a";
export const BRAND = "#0b5c43";

/** Words with a marker band that sweeps in behind them. */
export function Marker({ at, children, color = "#8ff0ca" }: {
  at: number;
  children: ReactNode;
  color?: string;
}) {
  const p = ramp(useCurrentFrame(), at, at + 16);
  return (
    <span style={{ position: "relative", whiteSpace: "nowrap", display: "inline-block" }}>
      <span
        style={{
          position: "absolute", left: "-0.12em", right: "-0.12em", top: "0.12em", bottom: "0.02em",
          background: color, borderRadius: "0.14em",
          transform: `scaleX(${p}) skewX(-3deg)`, transformOrigin: "left",
        }}
      />
      <span style={{ position: "relative" }}>{children}</span>
    </span>
  );
}

/** The headline at the side of a scene. */
export function Caption({ kicker, children, sub, style }: {
  kicker?: string;
  children: ReactNode;
  sub?: string;
  style?: CSSProperties;
}) {
  const frame = useCurrentFrame();
  return (
    <div style={{ position: "absolute", left: 130, top: 0, bottom: 0, width: 620, display: "flex",
      flexDirection: "column", justifyContent: "center", gap: 26, color: INK, ...style }}>
      {kicker && (
        <div style={{ ...fadeUp(frame, 4), fontSize: 22, fontWeight: 700, letterSpacing: "0.14em",
          textTransform: "uppercase", color: BRAND }}>
          {kicker}
        </div>
      )}
      <div style={{ ...fadeUp(frame, 8), fontSize: 68, fontWeight: 730, letterSpacing: "-0.035em",
        lineHeight: 1.1 }}>
        {children}
      </div>
      {sub && (
        <div style={{ ...fadeUp(frame, 18), fontSize: 28, lineHeight: 1.45, color: MUTED }}>{sub}</div>
      )}
    </div>
  );
}

/** A centred title above a screen. */
export function Title({ children }: { children: ReactNode }) {
  const frame = useCurrentFrame();
  return (
    <div style={{ ...fadeUp(frame, 4), position: "absolute", top: 54, left: 0, right: 0,
      textAlign: "center", fontSize: 56, fontWeight: 730, letterSpacing: "-0.035em", color: INK }}>
      {children}
    </div>
  );
}
