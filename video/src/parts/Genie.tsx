// The Mac's Genie effect: a window pours out of its Dock icon through a curved funnel.
// The window is drawn once to a picture (npm run window). Each frame, every pixel row of that
// picture is placed and stretched on its own, so the top leads the way up while the bottom is
// still narrow at the icon, and the sides curve smoothly.

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { cancelRender, continueRender, delayRender, Easing, interpolate, staticFile } from "remotion";

/** How far behind the top the bottom of the window travels, as a share of the move. */
const LAG = 0.75;
const slideCurve = Easing.bezier(0.55, 0, 0.25, 1);
const openCurve = Easing.bezier(0.3, 0, 0.2, 1);
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export interface Place {
  x: number;
  y: number;
}

/** Where the row at height v (0 top, 1 bottom) of the picture is, part way through. */
function edge(v: number, progress: number, from: Place & { width: number }, to: Place,
  width: number, height: number) {
  const along = interpolate(progress * (1 + LAG) - v * LAG, [0, 1], [0, 1], clamp);
  const slide = slideCurve(along);
  const open = openCurve(interpolate(along, [0, 0.7], [0, 1], clamp));
  return {
    y: from.y + (to.y - height / 2 + v * height - from.y) * slide,
    x: from.x + (to.x - from.x) * open,
    width: from.width + (width - from.width) * open,
  };
}

/** Load the picture once; the render waits for it. */
function usePicture(src: string) {
  const [picture, setPicture] = useState<HTMLImageElement | null>(null);
  const [handle] = useState(() => delayRender(`Genie picture ${src}`));
  useEffect(() => {
    const img = new Image();
    img.onload = () => {
      setPicture(img);
      continueRender(handle);
    };
    img.onerror = () => cancelRender(new Error(`Could not load ${src}. Run npm run window.`));
    img.src = staticFile(src);
  }, [src, handle]);
  return picture;
}

export default function Genie({ progress, from, to, image }: {
  /** 0 inside the icon, 1 landed. Nothing is drawn at 0 or 1. */
  progress: number;
  /** The icon's centre and width on screen. */
  from: Place & { width: number };
  /** The picture's centre on screen when landed. */
  to: Place;
  /** The window picture, drawn at its landed size. */
  image: { src: string; width: number; height: number };
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const picture = usePicture(image.src);

  useLayoutEffect(() => {
    const ctx = canvas.current?.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, 1920, 1080);
    if (!picture || progress <= 0 || progress >= 1) return;
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    ctx.globalAlpha = interpolate(progress, [0, 0.06], [0, 1], clamp);
    const { width, height } = image;
    const fade = ctx.globalAlpha;
    // Where every picture row lands on screen, kept in order top to bottom.
    const rows = Array.from({ length: height + 1 }, (_, r) =>
      edge(r / height, progress, from, to, width, height));
    for (let r = 1; r <= height; r++) rows[r].y = Math.max(rows[r].y, rows[r - 1].y);
    // Walk the screen one pixel row at a time and squeeze into it whatever part of the picture
    // lands there. No row is drawn twice, so the see-through shadow shows no seams.
    let r = 0;
    const source = (y: number) => {
      while (r < height && rows[r + 1].y <= y) r++;
      if (r >= height) return height;
      const span = rows[r + 1].y - rows[r].y;
      return Math.min(Math.max(r + (span > 0 ? (y - rows[r].y) / span : 0), 0), height);
    };
    const top = rows[0].y;
    const bottom = rows[height].y;
    for (let y = Math.floor(top); y < bottom; y++) {
      const from0 = source(Math.max(y, top));
      const to0 = source(Math.min(y + 1, bottom));
      if (to0 - from0 <= 0) continue;
      const mid = rows[Math.min(Math.floor((from0 + to0) / 2), height)];
      // The first and last screen rows are only partly covered: soften them.
      ctx.globalAlpha = fade * (Math.min(y + 1, bottom) - Math.max(y, top));
      ctx.drawImage(picture, 0, from0, width, to0 - from0, mid.x - mid.width / 2, y, mid.width, 1);
    }
  }, [picture, progress, from.x, from.y, from.width, to.x, to.y, image]);

  return <canvas ref={canvas} width={1920} height={1080}
    style={{ position: "absolute", inset: 0, width: 1920, height: 1080 }} />;
}
