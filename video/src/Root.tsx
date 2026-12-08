import type { ComponentType, ReactNode } from "react";
import { AbsoluteFill, Audio, Composition, interpolate, Sequence, staticFile, useCurrentFrame } from "remotion";
import "./fonts";
import "../../web/src/styles.css";
import "./video.css";
import { FPS, ramp } from "./motion";
import Canvas from "./parts/Canvas";
import * as Audit from "./scenes/Audit";
import * as Caught from "./scenes/Caught";
import * as CodeChecks from "./scenes/CodeChecks";
import * as EndCard from "./scenes/EndCard";
import * as Injection from "./scenes/Injection";
import * as Launch from "./scenes/Launch";
import * as Learns from "./scenes/Learns";
import * as ModelReads from "./scenes/ModelReads";
import * as Problem from "./scenes/Problem";
import * as Rerun from "./scenes/Rerun";
import * as Results from "./scenes/Results";
import * as Reveal from "./scenes/Reveal";
import * as RunLines from "./scenes/RunLines";
import * as Search from "./scenes/Search";
import type { Duck } from "./parts/Sound";

interface SceneModule {
  default: ComponentType;
  LENGTH: number;
  DUCK: Duck;
}

/** Order of the film. Each scene file sets its own length and the moments the music steps back. */
const SCENES: [string, SceneModule][] = [
  ["Problem", Problem],
  ["Launch", Launch],
  ["Reveal", Reveal],
  ["RunLines", RunLines],
  ["ModelReads", ModelReads],
  ["CodeChecks", CodeChecks],
  ["Injection", Injection],
  ["Caught", Caught],
  ["Results", Results],
  ["Learns", Learns],
  ["Rerun", Rerun],
  ["Audit", Audit],
  ["Search", Search],
  ["EndCard", EndCard],
];

const OVERLAP = 12;
/** Frames a scene stays mounted after it leaves the screen, so its sounds can ring out. */
const TAIL = 45;
const starts = SCENES.map((_, i) =>
  SCENES.slice(0, i).reduce((sum, [, scene]) => sum + scene.LENGTH - OVERLAP, 0),
);
const TOTAL = starts[SCENES.length - 1] + SCENES[SCENES.length - 1][1].LENGTH;

/** Music level: in over 1 s, out over the last 2 s, and about 7 dB down at each key moment. */
const DUCKED = 0.44;
const ducks = SCENES.flatMap(([, scene], i) =>
  scene.DUCK.map(([from, to]) => [starts[i] + from, starts[i] + to] as const));
const musicVolume = (frame: number) => {
  const duck = Math.min(1, ...ducks.map(([from, to]) =>
    1 - (1 - DUCKED) * Math.min(ramp(frame, from, from + 6), 1 - ramp(frame, to, to + 14))));
  const fades = interpolate(frame, [0, FPS, TOTAL - 2 * FPS, TOTAL], [0, 1, 1, 0], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return fades * duck;
};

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
        visibility: frame >= length ? "hidden" : undefined,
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
      <Audio src={staticFile("audio/music.wav")} volume={musicVolume} />
      {SCENES.map(([name, scene], i) => (
        <Sequence key={name} name={name} from={starts[i]} durationInFrames={scene.LENGTH + TAIL}>
          <Fade length={scene.LENGTH} first={i === 0} last={i === SCENES.length - 1}>
            <scene.default />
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
