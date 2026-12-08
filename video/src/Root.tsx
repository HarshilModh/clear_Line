import type { ComponentType, ReactNode } from "react";
import { AbsoluteFill, Audio, Composition, interpolate, Sequence, staticFile, useCurrentFrame } from "remotion";
import "./fonts";
import "../../web/src/styles.css";
import "./video.css";
import { FPS, ramp, SLOW } from "./motion";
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
import * as Rules from "./scenes/Rules";
import * as RunLines from "./scenes/RunLines";
import * as Search from "./scenes/Search";
import type { Duck } from "./parts/Sound";

interface SceneModule {
  default: ComponentType;
  /** Frames on the scene's own clock, which runs SLOW times slower than the film. */
  LENGTH: number;
  /** Film frames to hold the finished scene before it leaves. */
  HOLD?: number;
  /** The scene's last frame is the next scene's first, so cut instead of crossfading. */
  CUT?: boolean;
  DUCK: Duck;
}

/** Order of the film. Each scene file sets its own length and the moments the music steps back. */
const SCENES: [string, SceneModule][] = [
  ["Problem", Problem],
  ["Reveal", Reveal],
  ["Launch", Launch],
  ["RunLines", RunLines],
  ["Rules", Rules],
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
/** Film frames a finished scene stays still so it can be read, unless the scene sets HOLD. */
const HOLD = 45;
/** Frames a scene stays mounted after it leaves the screen, so its sounds can ring out. */
const TAIL = 45;
const lengths = SCENES.map(([, scene]) => Math.round(scene.LENGTH * SLOW) + (scene.HOLD ?? HOLD));
const starts = lengths.map((_, i) =>
  lengths.slice(0, i).reduce((sum, length) => sum + length - OVERLAP, 0),
);
const TOTAL = starts[SCENES.length - 1] + lengths[SCENES.length - 1];

/** Music level: in over 1 s, out over the last 2 s, and about 7 dB down at each key moment. */
const DUCKED = 0.44;
const ducks = SCENES.flatMap(([, scene], i) =>
  scene.DUCK.map(([from, to]) => [starts[i] + from * SLOW, starts[i] + to * SLOW] as const));
const musicVolume = (frame: number) => {
  const duck = Math.min(1, ...ducks.map(([from, to]) =>
    1 - (1 - DUCKED) * Math.min(ramp(frame, from, from + 6), 1 - ramp(frame, to, to + 14))));
  const fades = interpolate(frame, [0, FPS, TOTAL - 2 * FPS, TOTAL], [0, 1, 1, 0], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return fades * duck;
};

/** Soft blur and scale in and out, so neighbours cross over. */
function Fade({ length, first, last, cutIn, cutOut, children }: {
  length: number;
  first: boolean;
  last: boolean;
  cutIn: boolean;
  cutOut: boolean;
  children: ReactNode;
}) {
  const frame = useCurrentFrame();
  const enter = first || cutIn ? 1 : ramp(frame, 0, OVERLAP + 4);
  const leave = last || cutOut ? 0 : ramp(frame, length - OVERLAP, length);
  const gone = frame >= length || (cutOut && frame >= length - OVERLAP);
  const blur = (1 - enter) * 16 + leave * 16;
  return (
    <AbsoluteFill
      style={{
        opacity: enter * (1 - leave),
        visibility: gone ? "hidden" : undefined,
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
        <Sequence key={name} name={name} from={starts[i]} durationInFrames={lengths[i] + TAIL}>
          <Fade length={lengths[i]} first={i === 0} last={i === SCENES.length - 1}
            cutIn={!!SCENES[i - 1]?.[1].CUT} cutOut={!!scene.CUT}>
            <scene.default />
          </Fade>
        </Sequence>
      ))}
    </AbsoluteFill>
  );
}

export default function Root() {
  return (
    <>
      <Composition id="Demo" component={Film} durationInFrames={TOTAL} fps={FPS} width={1920}
        height={1080} />
      {/* The opened window as one picture, for Launch's Genie effect (npm run window). */}
      <Composition id="Window" component={Launch.WindowStill} durationInFrames={1} fps={FPS}
        width={Launch.GENIE_IMAGE.width} height={Launch.GENIE_IMAGE.height} />
    </>
  );
}
