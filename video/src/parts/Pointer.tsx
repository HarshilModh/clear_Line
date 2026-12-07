import { interpolate, useCurrentFrame } from "remotion";
import { glide, ramp } from "../motion";

export interface Stop {
  at: number;
  x: number;
  y: number;
}

/** A Mac pointer that glides between stops, presses, and can drag. */
export default function Pointer({ stops, clicks = [], holds = [], size = 1 }: {
  stops: Stop[];
  clicks?: number[];
  holds?: [number, number][];
  size?: number;
}) {
  const frame = useCurrentFrame();
  const next = stops.findIndex((s) => s.at > frame);
  const b = next === -1 ? stops[stops.length - 1] : stops[Math.max(next, 0)];
  const a = next === -1 ? b : stops[Math.max(next - 1, 0)];
  const t = a === b ? 1 : interpolate(frame, [a.at, b.at], [0, 1], {
    easing: glide, extrapolateLeft: "clamp", extrapolateRight: "clamp",
  });
  const x = a.x + (b.x - a.x) * t;
  const y = a.y + (b.y - a.y) * t - Math.sin(t * Math.PI) * Math.min(40, Math.abs(b.x - a.x) / 14);
  const pressed =
    clicks.some((c) => frame >= c - 2 && frame < c + 5) ||
    holds.some(([from, to]) => frame >= from && frame < to);
  return (
    <>
      {clicks.map((c) => {
        const p = ramp(frame, c, c + 14);
        return p > 0 && p < 1 ? (
          <div key={c} style={{ position: "absolute", left: x - 34, top: y - 34, width: 68,
            height: 68, borderRadius: 99, border: "3px solid #12b886", opacity: 1 - p,
            transform: `scale(${0.3 + p})`, zIndex: 60 }} />
        ) : null;
      })}
      <svg width={34 * size} height={46 * size} viewBox="0 0 17 23"
        style={{ position: "absolute", left: x - 2, top: y - 2, zIndex: 61,
          transform: `scale(${pressed ? 0.84 : 1})`, transformOrigin: "2px 2px",
          filter: "drop-shadow(0 3px 5px rgba(0,0,0,0.3))" }}>
        <path d="M1 1v17.5l4.2-3.9 2.9 6.9 3.2-1.4-2.9-6.8h5.9z" fill="#000" stroke="#fff"
          strokeWidth="1.2" strokeLinejoin="round" />
      </svg>
    </>
  );
}
