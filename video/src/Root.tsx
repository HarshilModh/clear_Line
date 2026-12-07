import type { ComponentType, ReactNode } from "react";
import { AbsoluteFill, Composition, Sequence, useCurrentFrame } from "remotion";
import "./fonts";
import "../../web/src/styles.css";
import "./video.css";
import { FPS, ramp } from "./motion";
import Canvas from "./parts/Canvas";
import Audit from "./scenes/Audit";
import Caught from "./scenes/Caught";
import CodeChecks from "./scenes/CodeChecks";
import EndCard from "./scenes/EndCard";
import Injection from "./scenes/Injection";
import Launch from "./scenes/Launch";
import Learns from "./scenes/Learns";
import ModelReads from "./scenes/ModelReads";
import Problem from "./scenes/Problem";
import Queue from "./scenes/Queue";
import Rerun from "./scenes/Rerun";
import Results from "./scenes/Results";
import Reveal from "./scenes/Reveal";
import RunLines from "./scenes/RunLines";

/** Order and length of the film. Move a line to move a scene. */
const SCENES: [string, ComponentType, number][] = [
  ["Problem", Problem, 207],
  ["Launch", Launch, 132],
  ["Reveal", Reveal, 117],
  ["RunLines", RunLines, 162],
  ["ModelReads", ModelReads, 177],
  ["CodeChecks", CodeChecks, 147],
  ["Injection", Injection, 147],
  ["Caught", Caught, 162],
  ["Results", Results, 177],
  ["Queue", Queue, 117],
  ["Learns", Learns, 180],
  ["Rerun", Rerun, 117],
  ["Audit", Audit, 147],
  ["EndCard", EndCard, 165],
];

const OVERLAP = 12;
const starts = SCENES.map((_, i) =>
  SCENES.slice(0, i).reduce((sum, [, , length]) => sum + length - OVERLAP, 0),
);
const TOTAL = starts[SCENES.length - 1] + SCENES[SCENES.length - 1][2];

/** Soft blur and scale in and out, so neighbours cross over. */
function Fade({ length, first, last, children }: {
  length: number;
  first: boolean;
  last: boolean;
  children: ReactNode;
}) {
  const frame = useCurrentFrame();
  const enter = first ? 1 : ramp(frame, 0, OVERLAP + 4);
  const leave = last ? 0 : ramp(frame, length - OVERLAP, length);
  const blur = (1 - enter) * 16 + leave * 16;
  return (
    <AbsoluteFill
      style={{
        opacity: enter * (1 - leave),
        filter: blur > 0.1 ? `blur(${blur}px)` : undefined,
        transform: `scale(${0.96 + 0.04 * enter + 0.035 * leave})`,
      }}
    >
      {children}
    </AbsoluteFill>
  );
}

function Film() {
  return (
    <AbsoluteFill>
      <Canvas />
      {SCENES.map(([name, Scene, length], i) => (
        <Sequence key={name} name={name} from={starts[i]} durationInFrames={length}>
          <Fade length={length} first={i === 0} last={i === SCENES.length - 1}>
            <Scene />
          </Fade>
        </Sequence>
      ))}
    </AbsoluteFill>
  );
}

export default function Root() {
  return (
    <Composition id="Demo" component={Film} durationInFrames={TOTAL} fps={FPS} width={1920}
      height={1080} />
  );
}
