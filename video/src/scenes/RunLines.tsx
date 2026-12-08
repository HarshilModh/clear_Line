import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data } from "../data";
import { fadeUp, glide, ramp } from "../motion";
import AppWindow, { HEIGHT, WIDTH } from "../parts/AppWindow";
import Pointer from "../parts/Pointer";
import { type Duck, Sfx } from "../parts/Sound";
import { Flow, Proof } from "../parts/Screens";

export const LENGTH = 150;
const CLICK = 46;
const TOAST = CLICK + 54;
const lit = (frame: number) => Math.floor(ramp(frame, CLICK + 6, CLICK + 48) * 6);
/** The frames where each stage of the flow lights up. */
const LIT_AT = Array.from({ length: 80 }, (_, f) => CLICK + f)
  .filter((f) => lit(f) > lit(f - 1));
export const DUCK: Duck = [[TOAST - 2, TOAST + 24]];

export default function RunLines() {
  const frame = useCurrentFrame();
  const fill = frame < CLICK + 4 ? 0 : Math.max(0.04, ramp(frame, CLICK + 4, CLICK + 52, glide));
  const closer = ramp(frame, 100, 150, glide);
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
      <div style={{ position: "relative", width: WIDTH, height: HEIGHT,
        transform: `scale(${1.34 + 0.05 * closer})` }}>
        <AppWindow page="Overview" ran={fill > 0}
          subtitle="The model never makes a match. Code checks every claim.">
          <Proof />
          <Flow fill={fill} lit={lit(frame)} />
        </AppWindow>
        <Pointer size={0.75}
          stops={[{ at: 0, x: 760, y: 640 }, { at: CLICK - 6, x: 1160, y: 290 },
            { at: CLICK + 12, x: 1160, y: 290 }, { at: CLICK + 50, x: 1010, y: 600 }]}
          clicks={[CLICK]} />
        <div className="toast" style={{ ...fadeUp(frame, TOAST), position: "absolute",
          left: 258, bottom: 22 }}>
          {data.firstRun.new_writes} new ledger writes.
        </div>
      </div>
      <Sfx at={0} name="whoosh" volume={0.35} />
      <Sfx at={CLICK} name="click" volume={0.9} />
      {LIT_AT.map((at, i) => <Sfx key={at} at={at} name={`bit${(i % 3) + 1}` as "bit1"} volume={0.55} />)}
      <Sfx at={TOAST} name="chime" volume={0.75} />
    </AbsoluteFill>
  );
}
