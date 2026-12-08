import { Play } from "lucide-react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data } from "../data";
import { fadeUp, pop } from "../motion";
import { Stage } from "../parts/Bits";
import Pointer from "../parts/Pointer";
import { type Duck, Sfx } from "../parts/Sound";
import { Caption, Marker } from "../parts/Text";

const CLICKS = [30, 66];
export const LENGTH = 108;
export const DUCK: Duck = [];

export default function Rerun() {
  const frame = useCurrentFrame();
  const last = [...CLICKS].reverse().find((c) => frame >= c);
  const pulse = last === undefined ? 1 : 1 + 0.07 * Math.max(0, 1 - pop(frame, last));
  return (
    <AbsoluteFill>
      <Caption kicker="Idempotent writes"
        sub="Each write has a key made from the bank line, the invoices and the amounts. The ledger refuses it twice.">
        Run it again.<br />
        <Marker at={48}>Nothing doubles.</Marker>
      </Caption>
      <Stage width={460} scale={1.6} style={{ position: "relative", height: 330, alignItems: "center",
        gap: 10 }}>
        <h3>Ledger writes</h3>
        <p className="figure" style={{ fontSize: 96, transform: `scale(${pulse})` }}>
          {data.summary.ledger.decisions}
        </p>
        <span className="button primary" style={{ height: 40, padding: "0 28px" }}>
          <Play size={15} />Run
        </span>
        <div style={{ ...fadeUp(frame, CLICKS[0] + 6), marginTop: 12, background: "#081611",
          color: "#fff", borderRadius: 12, padding: "11px 16px", fontSize: 13, fontWeight: 500 }}>
          {data.rerun.new_writes} new ledger writes. {data.rerun.skipped} lines skipped as already applied.
        </div>
        <Pointer size={0.65}
          stops={[{ at: 0, x: 400, y: 290 }, { at: 26, x: 240, y: 196 }, { at: 74, x: 240, y: 196 },
            { at: 96, x: 370, y: 300 }]}
          clicks={CLICKS} />
      </Stage>
      <Sfx at={0} name="whoosh2" volume={0.35} />
      {CLICKS.map((at) => <Sfx key={at} at={at} name="click" volume={0.85} />)}
      <Sfx at={CLICKS[0] + 6} name="pop" volume={0.5} />
    </AbsoluteFill>
  );
}
