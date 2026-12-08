// Render stills at the given frames and tile them into contact sheets of eight.
// Usage: node scripts/sheet.mjs 40 100 160 ...   (frames of the Demo composition)
import { execFileSync } from "node:child_process";
import { mkdirSync, rmSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const frames = process.argv.slice(2).map(Number);
const out = path.join(root, "out", "sheet");
rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });

const serveUrl = await bundle({ entryPoint: path.join(root, "src", "index.ts") });
const composition = await selectComposition({ serveUrl, id: "Demo" });
const files = [];
for (const frame of frames) {
  const output = path.join(out, `f-${String(frame).padStart(4, "0")}.png`);
  await renderStill({ composition, serveUrl, output, frame, scale: 0.5 });
  files.push(output);
}
for (let i = 0; i < files.length; i += 8) {
  const sheet = path.join(root, "out", `sheet-${i / 8 + 1}.png`);
  execFileSync("python3", [path.join(root, "scripts", "tile.py"), sheet, ...files.slice(i, i + 8)],
    { stdio: "inherit" });
}
