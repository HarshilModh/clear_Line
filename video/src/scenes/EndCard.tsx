import { AbsoluteFill, useCurrentFrame } from "remotion";
import { fadeUp, glide, pop, ramp, typed } from "../motion";
import Logo, { Wordmark } from "../parts/Logo";
import { INK, Marker, MUTED } from "../parts/Text";

const COMMANDS: [string, number][] = [
  ["uv sync", 62],
  ["npm --prefix web install", 72],
  ["uv run --offline python demo.py", 92],
];

export default function EndCard() {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", gap: 34, color: INK }}>
      <div style={{ display: "flex", alignItems: "center", gap: 34 }}>
        <div style={{ transform: `scale(${0.5 + 0.5 * pop(frame, 4)})`,
          filter: "drop-shadow(0 24px 34px rgba(18,184,134,0.32))" }}>
          <Logo size={140} apart={1 - ramp(frame, 8, 30, glide)} />
        </div>
        <div style={fadeUp(frame, 16)}><Wordmark size={116} /></div>
      </div>
      <div style={{ ...fadeUp(frame, 30), fontSize: 66, fontWeight: 730, letterSpacing: "-0.035em" }}>
        The model reads. <Marker at={44}>Code decides.</Marker>
      </div>
      <div style={{ ...fadeUp(frame, 50), fontSize: 32, color: MUTED }}>
        Run it on your laptop. The demo works offline, with one command.
      </div>
      <div style={{ ...fadeUp(frame, 56), width: 900, marginTop: 8, background: "#081611",
        borderRadius: 20, padding: "26px 38px", fontSize: 29, lineHeight: 1.75, color: "#e3f1ea",
        boxShadow: "0 40px 80px -24px rgba(8,22,17,0.45)" }} className="mono">
        {COMMANDS.map(([command, at], i) => (
          <div key={command} style={{ display: "flex", gap: 16, whiteSpace: "nowrap" }}>
            <span style={{ color: "#45e0a8" }}>$</span>
            <span>{typed(command, frame, at, 1.4)}</span>
            {i < 2 && (
              <span style={{ marginLeft: "auto", color: "#6f8a80", opacity: ramp(frame, at + 18, at + 26) }}>
                # once
              </span>
            )}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
}
