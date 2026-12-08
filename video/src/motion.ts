import type { CSSProperties } from "react";
import { Easing, interpolate, spring, useCurrentFrame } from "remotion";

export const FPS = 30;

/** Scenes run this much slower than the film, so there is time to read. */
export const SLOW = 1.1;

/** A scene's own clock: the film's frames, slowed. Every scene constant counts in these. */
export const useFrame = () => useCurrentFrame() / SLOW;
export const ease = Easing.bezier(0.22, 1, 0.36, 1);
export const glide = Easing.bezier(0.45, 0, 0.2, 1);

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 0 to 1 between two frames, eased. */
export const ramp = (frame: number, from: number, to: number, curve = ease) =>
  interpolate(frame, [from, to], [0, 1], { ...clamp, easing: curve });

/** A small springy arrival, 0 to 1 with a little overshoot. */
export const pop = (frame: number, at: number) =>
  spring({ frame: frame - at, fps: FPS, config: { damping: 13, stiffness: 170, mass: 0.7 } });

export const popStyle = (frame: number, at: number): CSSProperties => ({
  opacity: ramp(frame, at, at + 6),
  transform: `scale(${0.85 + 0.15 * pop(frame, at)})`,
});

export const fadeUp = (frame: number, at: number, distance = 18): CSSProperties => {
  const p = ramp(frame, at, at + 16);
  return { opacity: p, transform: `translateY(${(1 - p) * distance}px)` };
};

/** Streaming and typing: the first part of a text. */
export const typed = (text: string, frame: number, at: number, perFrame = 1) =>
  text.slice(0, Math.max(0, Math.floor((frame - at) * perFrame)));

export const dollars = (cents: number) =>
  (cents / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });
