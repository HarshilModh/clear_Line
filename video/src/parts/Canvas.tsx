import { AbsoluteFill, useCurrentFrame } from "remotion";

/** Off-white, a soft mint glow that drifts, and a faint grid. */
export default function Canvas() {
  const frame = useCurrentFrame();
  const x = 50 + 14 * Math.sin(frame / 240);
  const y = 40 + 8 * Math.cos(frame / 190);
  return (
    <AbsoluteFill style={{ background: "#f6f7f4" }}>
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(11,92,67,0.065) 1px, transparent 1px), linear-gradient(90deg, rgba(11,92,67,0.065) 1px, transparent 1px)",
          backgroundSize: "80px 80px",
          backgroundPosition: "-1px -1px",
          maskImage: "radial-gradient(ellipse at 50% 45%, #000 0%, transparent 75%)",
        }}
      />
      <AbsoluteFill
        style={{
          background: `radial-gradient(900px 700px at ${x}% ${y}%, rgba(69,224,168,0.2), transparent 70%)`,
        }}
      />
    </AbsoluteFill>
  );
}
