// Sound effects, placed on the same frame constants as the animation they belong to.
// The files are made by scripts/make_audio.py.

import { Audio, Sequence, staticFile } from "remotion";
import { SLOW } from "../motion";

export type Effect =
  | "click" | "pop" | "chime" | "thud" | "blip" | "swell" | "sting" | "whoosh" | "whoosh2"
  | "tick1" | "tick2" | "tick3" | "bit1" | "bit2" | "bit3";

/** Ranges of a scene's own frames where the music steps back. */
export type Duck = [number, number][];

/** One effect at a frame of the scene's own (slowed) clock. */
export function Sfx({ at, name, volume = 1 }: { at: number; name: Effect; volume?: number }) {
  return (
    <Sequence from={Math.round(at * SLOW)} layout="none" name={name}>
      <Audio src={staticFile(`audio/${name}.wav`)} volume={volume} />
    </Sequence>
  );
}

/** Key ticks or data bits every few frames, for typing and streaming text. */
export function Ticks({ from, to, every = 2, kind = "tick", volume = 0.5 }: {
  from: number;
  to: number;
  every?: number;
  kind?: "tick" | "bit";
  volume?: number;
}) {
  const ticks = [];
  for (let at = from, k = 0; at < to; at += every, k++) {
    const name = `${kind}${(k * 7) % 3 + 1}` as Effect;
    ticks.push(<Sfx key={at} at={at} name={name} volume={volume * (k % 3 === 1 ? 0.75 : 1)} />);
  }
  return <>{ticks}</>;
}
