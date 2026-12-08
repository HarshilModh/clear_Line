import { Check } from "lucide-react";
import type { CSSProperties } from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { fadeUp, popStyle, ramp } from "../motion";
import { Stage } from "../parts/Bits";
import { type Duck, Sfx, Ticks } from "../parts/Sound";
import { Caption, Marker } from "../parts/Text";

// From the invoice search table in the README, measured on a laptop with `make bench`.
const BENCH = { invoices: 100, groups: "4,087,975", everySeconds: 10.1, prunedMs: 0.3 };

export const LENGTH = 108;
const COUNT = [14, 72] as const;
const PRUNED = 22;
const SAME = 76;
export const DUCK: Duck = [[PRUNED - 2, PRUNED + 24]];

function Row({ label, value, fill, tint, style }: {
  label: string;
  value: string;
  fill: number;
  tint: string;
  style?: CSSProperties;
}) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 7, ...style }}>
      <div style={{ display: "flex", alignItems: "baseline" }}>
        <strong>{label}</strong>
        <span className="mono right" style={{ fontSize: 20, fontWeight: 650,
          fontVariantNumeric: "tabular-nums" }}>{value}</span>
      </div>
      <span className="track">
        <span className="fill" style={{ width: `${fill * 100}%`, background: tint }} />
      </span>
    </div>
  );
}

export default function Search() {
  const frame = useCurrentFrame();
  const every = ramp(frame, COUNT[0], COUNT[1], (t) => t);
  const pruned = frame >= PRUNED;
  return (
    <AbsoluteFill>
      <Caption kicker="Invoice search"
        sub="Tier 1 looks for any group of up to 4 open invoices that explains a payment. Groups that cannot fit are skipped early.">
        Big ledgers<br />stay <Marker at={PRUNED + 4}>fast.</Marker>
      </Caption>
      <Stage width={540} scale={1.5} style={{ gap: 14 }}>
        <div className="card-head" style={{ margin: 0 }}>
          <h2>One payer, {BENCH.invoices} open invoices</h2>
        </div>
        <p className="muted" style={{ marginTop: -8 }}>{BENCH.groups} possible groups</p>
        <Row label="Try every group" tint="#b9bfb6" fill={every}
          value={`${(BENCH.everySeconds * every).toFixed(1)} s`} style={fadeUp(frame, 6)} />
        <Row label="Pruned search" tint="var(--brand)" fill={pruned ? 0.012 : 0}
          value={pruned ? `${BENCH.prunedMs} ms` : "…"} style={fadeUp(frame, 10)} />
        <div style={{ ...popStyle(frame, PRUNED + 4), display: "flex", gap: 8 }}>
          <span className="badge tier0"><Check size={13} />Done first</span>
          <span className="badge tier0"><Check size={13} />Same answers</span>
        </div>
        <p className="note good" style={fadeUp(frame, SAME)}>
          Same groups, in the same order. A test checks it on 3,000 random cases.
        </p>
      </Stage>
      <Sfx at={0} name="whoosh2" volume={0.35} />
      <Ticks from={COUNT[0]} to={COUNT[1]} every={6} kind="bit" volume={0.28} />
      <Sfx at={PRUNED} name="chime" volume={0.75} />
    </AbsoluteFill>
  );
}
