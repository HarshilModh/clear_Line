// Draw stills of chosen frames and tile them into one contact sheet.
// Usage: npm run sheet -- <name> <frame> <frame> ...   (frames count from the film's start)

import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import { execFileSync } from "node:child_process";
import path from "node:path";

const [name, ...frames] = process.argv.slice(2);
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const composition = await selectComposition({ serveUrl, id: "Demo" });
const files = [];
for (const frame of frames.map(Number)) {
  const output = path.resolve(`out/stills/${name}-${frame}.png`);
  await renderStill({ serveUrl, composition, frame, output, scale: 0.5 });
  files.push(output);
}
execFileSync("python3", ["scripts/tile.py", `out/${name}.png`, ...files], { stdio: "inherit" });
