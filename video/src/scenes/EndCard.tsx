import { ArrowRight } from "lucide-react";
import { AbsoluteFill } from "remotion";
import { fadeUp, glide, pop, popStyle, ramp, typed, useFrame } from "../motion";
import Logo, { Wordmark } from "../parts/Logo";
import { type Duck, Sfx } from "../parts/Sound";
import { INK, Marker, MUTED } from "../parts/Text";

const URL = "clearline-demo.onrender.com";
const REPO = "github.com/HarshilModh/clear_Line";

export const HOLD = 30;
export const LENGTH = 162;
const LOGO = 4;
const TAGLINE = 30;
const CTA = 62;
const URL_AT = CTA + 8;
const REPO_AT = 92;
export const DUCK: Duck = [[0, 40]];

export default function EndCard() {
  const frame = useFrame();
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", gap: 40, color: INK }}>
      <div style={{ display: "flex", alignItems: "center", gap: 34 }}>
        <div style={{ transform: `scale(${0.5 + 0.5 * pop(frame, LOGO)})`,
          filter: "drop-shadow(0 24px 34px rgba(18,184,134,0.32))" }}>
          <Logo size={140} apart={1 - ramp(frame, LOGO + 4, LOGO + 26, glide)} />
        </div>
        <div style={fadeUp(frame, LOGO + 12)}><Wordmark size={116} /></div>
      </div>
      <div style={{ ...fadeUp(frame, TAGLINE), fontSize: 66, fontWeight: 730, letterSpacing: "-0.035em" }}>
        The model reads. <Marker at={TAGLINE + 14}>Code decides.</Marker>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 26, marginTop: 10 }}>
        <span className="button primary" style={{ ...popStyle(frame, CTA), height: 76, padding: "0 38px",
          fontSize: 32, borderRadius: 18, gap: 14, boxShadow: "0 24px 50px -18px rgba(11,92,67,0.55)" }}>
          Try the live demo <ArrowRight size={30} />
        </span>
        <span className="mono" style={{ ...fadeUp(frame, URL_AT - 4), fontSize: 34, minWidth: 600 }}>
          {typed(URL, frame, URL_AT, 1.6)}
          {frame < URL_AT + URL.length / 1.6 + 8 && frame >= URL_AT &&
            <span style={{ color: "#12b886" }}>▍</span>}
        </span>
      </div>
      <div style={{ ...fadeUp(frame, REPO_AT), fontSize: 28, color: MUTED }}>
        <span className="mono" style={{ color: INK }}>{REPO}</span>
        &nbsp;&nbsp;·&nbsp;&nbsp;MIT&nbsp;&nbsp;·&nbsp;&nbsp;runs offline with <span className="mono">make demo</span>
      </div>
      <Sfx at={LOGO - 2} name="sting" volume={0.95} />
      <Sfx at={CTA} name="pop" volume={0.6} />
    </AbsoluteFill>
  );
}
