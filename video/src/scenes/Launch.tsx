import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import { ramp, glide } from "../motion";
import AppWindow, { HEIGHT, WIDTH } from "../parts/AppWindow";
import Logo from "../parts/Logo";
import Pointer from "../parts/Pointer";
import { type Duck, Sfx } from "../parts/Sound";
import { Flow, Proof } from "../parts/Screens";

const APPS = ["finder", "chrome", "mail", "messages", "notes", "terminal", "vscode", "clearline",
  "settings", "|", "downloads", "trash"];
const ICON = 96;
const GAP = 14;
const SEPARATOR = 18;

/** Where every dock item sits when the pointer is at `x` (null: not near the dock). */
function dock(x: number | null, strength: number) {
  const base = APPS.map((a) => (a === "|" ? SEPARATOR : ICON));
  const centres = (widths: number[]) => {
    const total = widths.reduce((s, w) => s + w + GAP, -GAP);
    let at = 960 - total / 2;
    return widths.map((w) => {
      const centre = at + w / 2;
      at += w + GAP;
      return centre;
    });
  };
  const still = centres(base);
  const scales = APPS.map((a, i) => {
    if (x === null || a === "|") return 1;
    const near = Math.max(0, 1 - ((still[i] - x) / 230) ** 2);
    return 1 + 0.6 * near * strength;
  });
  const widths = base.map((w, i) => w * scales[i]);
  return { scales, widths, centres: centres(widths) };
}

const HOME = dock(null, 0).centres[APPS.indexOf("clearline")];
const TARGET = dock(HOME, 1).centres[APPS.indexOf("clearline")];
export const LENGTH = 126;
const CLICK = 66;
const GROW = [84, 116] as const;
export const DUCK: Duck = [[CLICK, GROW[1] + 4]];

export default function Launch() {
  const frame = useCurrentFrame();
  const x = 330 + (HOME - 330) * ramp(frame, 14, 54, glide);
  const strength = ramp(frame, 10, 24) * (1 - ramp(frame, 104, 118));
  const { scales, widths, centres } = dock(x, strength);
  const bounce = frame > CLICK && frame < CLICK + 30
    ? Math.abs(Math.sin(((frame - CLICK) / 15) * Math.PI)) * 46 : 0;
  const grow = ramp(frame, GROW[0], GROW[1], glide);
  const icon = centres[APPS.indexOf("clearline")];

  return (
    <AbsoluteFill style={{ background: "linear-gradient(150deg, #dff7ec 0%, #eef2fb 48%, #fbeef6 100%)" }}>
      <div style={{ height: 44, display: "flex", alignItems: "center", gap: 30, padding: "0 24px",
        background: "rgba(255,255,255,0.65)", fontSize: 20, color: "#101614" }}>
        <span style={{ fontSize: 24 }}>{""}</span>
        <strong>Finder</strong>
        {["File", "Edit", "View", "Go", "Window", "Help"].map((m) => <span key={m}>{m}</span>)}
        <span style={{ marginLeft: "auto" }}>Mon Dec 7&nbsp;&nbsp;9:41 AM</span>
      </div>

      <div style={{ position: "absolute", left: centres[0] - widths[0] / 2 - 20, bottom: 18,
        width: centres[APPS.length - 1] + widths[APPS.length - 1] / 2 - (centres[0] - widths[0] / 2) + 40,
        height: ICON + 28, borderRadius: 34, background: "rgba(255,255,255,0.6)",
        border: "1px solid rgba(255,255,255,0.9)", boxShadow: "0 24px 60px -18px rgba(20,40,60,0.3)" }} />

      {APPS.map((app, i) => {
        const size = ICON * scales[i];
        const left = centres[i] - widths[i] / 2;
        if (app === "|") {
          return <div key={app} style={{ position: "absolute", left: centres[i] - 1, bottom: 36,
            width: 2, height: ICON - 8, background: "rgba(0,0,0,0.16)" }} />;
        }
        const bottom = 32 + (app === "clearline" ? bounce : 0);
        return (
          <div key={app} style={{ position: "absolute", left, bottom, width: size, height: size }}>
            {app === "clearline" ? (
              <div style={{ padding: size * 0.09 }}><Logo size={size * 0.82} /></div>
            ) : (
              <Img src={staticFile(`icons/${app}.png`)} style={{ width: size, height: size }} />
            )}
          </div>
        );
      })}
      {frame > CLICK + 6 && (
        <div style={{ position: "absolute", left: icon - 3, bottom: 22, width: 6, height: 6,
          borderRadius: 6, background: "#333" }} />
      )}

      <div style={{ position: "absolute", left: icon - 80, width: 160, bottom: 214,
        textAlign: "center", opacity: ramp(frame, 50, 58) * (1 - ramp(frame, 80, 88)) }}>
        <span style={{ background: "rgba(255,255,255,0.95)", borderRadius: 10, padding: "8px 18px",
          fontSize: 21, boxShadow: "0 8px 24px rgba(0,0,0,0.14)" }}>clear_Line</span>
      </div>

      <Pointer
        stops={[{ at: 0, x: 250, y: 720 }, { at: 14, x: 330, y: 1000 }, { at: 54, x: TARGET, y: 996 },
          { at: 90, x: TARGET, y: 996 }, { at: 120, x: 1500, y: 700 }]}
        clicks={[CLICK]}
      />

      {grow > 0 && (
        <div style={{ position: "absolute",
          left: icon + (960 - icon) * grow - WIDTH / 2,
          top: 990 + (562 - 990) * grow - HEIGHT / 2,
          transform: `scale(${0.06 + (1.34 - 0.06) * grow})`, opacity: ramp(frame, GROW[0], GROW[0] + 8) }}>
          <AppWindow page="Overview" ran={false}
            subtitle="The model never makes a match. Code checks every claim.">
            <Proof />
            <Flow fill={0} />
          </AppWindow>
        </div>
      )}
      <Sfx at={0} name="whoosh" volume={0.35} />
      <Sfx at={CLICK} name="click" volume={0.9} />
      {/* The swell peaks 45 frames in, as the window lands. */}
      <Sfx at={GROW[1] - 45} name="swell" volume={0.85} />
    </AbsoluteFill>
  );
}
