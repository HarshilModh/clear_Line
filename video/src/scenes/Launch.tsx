import { AbsoluteFill, Img, staticFile } from "remotion";
import { glide, ramp, SLOW, useFrame } from "../motion";
import AppWindow, { HEIGHT, WIDTH } from "../parts/AppWindow";
import Genie from "../parts/Genie";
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
export const HOLD = 0;
/** The window lands exactly where RunLines starts, so the film cuts straight on. */
export const CUT = true;
export const LENGTH = 126;
const CLICK = 66;
const GROW = [82, 112] as const;
// RunLines' first frame: its window centred at 1.34x, its pointer at (760, 640) in the window.
const LANDED = { x: 960, y: 540, scale: 1.34 };
const HANDOFF = { x: LANDED.x + (760 - WIDTH / 2) * LANDED.scale,
  y: LANDED.y + (640 - HEIGHT / 2) * LANDED.scale };
/** The window picture, with room around it for its shadow. Made by npm run window. */
const PAD = 150;
export const GENIE_IMAGE = { src: "images/window.png",
  width: Math.ceil(WIDTH * LANDED.scale) + 2 * PAD, height: Math.ceil(HEIGHT * LANDED.scale) + 2 * PAD };
export const DUCK: Duck = [[CLICK, GROW[1] + 4]];

/** The app as it first opens: the overview before anything has run. */
export function Screen() {
  return (
    <AppWindow page="Overview" ran={false}
      subtitle="The model never makes a match. Code checks every claim.">
      <Proof />
      <Flow fill={0} />
    </AppWindow>
  );
}

/** The opened window drawn once, at its landed size, for the Genie to bend. See Root's Window. */
export function WindowStill() {
  const width = WIDTH * LANDED.scale;
  const height = HEIGHT * LANDED.scale;
  return (
    <div style={{ position: "absolute", left: (GENIE_IMAGE.width - width) / 2,
      top: (GENIE_IMAGE.height - height) / 2, transform: `scale(${LANDED.scale})`,
      transformOrigin: "0 0" }}>
      {/* Only this picture needs a see-through page, so the corners and shadow keep their alpha. */}
      <style>{":root { background: transparent; }"}</style>
      <Screen />
    </div>
  );
}

export default function Launch() {
  const frame = useFrame();
  const x = 330 + (HOME - 330) * ramp(frame, 14, 54, glide);
  const strength = ramp(frame, 10, 24) * (1 - ramp(frame, 104, 118));
  const { scales, widths, centres } = dock(x, strength);
  const bounce = frame > CLICK && frame < CLICK + 30
    ? Math.abs(Math.sin(((frame - CLICK) / 15) * Math.PI)) * 46 : 0;
  const grow = ramp(frame, GROW[0], GROW[1], (t) => t);
  const icon = centres[APPS.indexOf("clearline")];
  const desktop = 1 - ramp(frame, GROW[0] + 12, GROW[1], glide);

  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ opacity: desktop,
        background: "linear-gradient(150deg, #dff7ec 0%, #eef2fb 48%, #fbeef6 100%)" }}>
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

      </AbsoluteFill>

      <Genie progress={grow} from={{ x: icon, y: 1000, width: ICON * 0.8 }} to={LANDED}
        image={GENIE_IMAGE} />
      {grow >= 1 && (
        // Landed: the real window, exactly where RunLines draws it.
        <div style={{ position: "absolute", left: LANDED.x - WIDTH / 2, top: LANDED.y - HEIGHT / 2,
          transform: `scale(${LANDED.scale})` }}>
          <Screen />
        </div>
      )}
      <Pointer
        stops={[{ at: 0, x: 250, y: 720 }, { at: 14, x: 330, y: 1000 }, { at: 54, x: TARGET, y: 996 },
          { at: 90, x: TARGET, y: 996 }, { at: GROW[1] - 4, x: HANDOFF.x, y: HANDOFF.y }]}
        clicks={[CLICK]}
      />

      <Sfx at={0} name="whoosh" volume={0.35} />
      <Sfx at={CLICK} name="click" volume={0.9} />
      {/* The swell peaks 45 film frames in, as the window lands. */}
      <Sfx at={GROW[1] - 45 / SLOW} name="swell" volume={0.85} />
    </AbsoluteFill>
  );
}
