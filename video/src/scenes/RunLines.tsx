import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data } from "../data";
import { fadeUp, glide, ramp } from "../motion";
import AppWindow, { HEIGHT, WIDTH } from "../parts/AppWindow";
import Pointer from "../parts/Pointer";
import { Flow, Proof } from "../parts/Screens";

const CLICK = 46;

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
          <Flow fill={fill} lit={Math.floor(ramp(frame, CLICK + 6, CLICK + 48) * 6)} />
        </AppWindow>
        <Pointer size={0.75}
          stops={[{ at: 0, x: 760, y: 640 }, { at: CLICK - 6, x: 1160, y: 290 },
            { at: CLICK + 12, x: 1160, y: 290 }, { at: CLICK + 50, x: 1010, y: 600 }]}
          clicks={[CLICK]} />
        <div className="toast" style={{ ...fadeUp(frame, CLICK + 54), position: "absolute",
          left: 258, bottom: 22 }}>
          {data.firstRun.new_writes} new ledger writes.
        </div>
      </div>
    </AbsoluteFill>
  );
}
