import { Link2 } from "lucide-react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data } from "../data";
import { fadeUp, popStyle, ramp, typed } from "../motion";
import { Stage } from "../parts/Bits";
import { type Duck, Sfx, Ticks } from "../parts/Sound";
import { Caption, Marker } from "../parts/Text";

export const LENGTH = 132;
const FORGE = 54;
const TERMINAL = 62;
const TYPE_AT = 66;
const RATE = 1.6;
const BROKEN = 96;
const RECORD_AT = (i: number) => 8 + i * 8;
export const DUCK: Duck = [[BROKEN - 2, BROKEN + 26]];
const COMMAND = "python -m clearline.audit audit.jsonl";

export default function Audit() {
  const frame = useCurrentFrame();
  const bad = data.forgedBreaksAt! - 1;
  const command = typed(COMMAND, frame, TYPE_AT, RATE);
  return (
    <AbsoluteFill>
      <Caption kicker="Audit trail"
        sub="Each record holds the hash of the one before it. Edit one, and the check names the line.">
        Every decision<br />is on <Marker at={30}>a chain.</Marker>
      </Caption>
      <Stage width={560} scale={1.5} style={{ gap: 8 }}>
        {data.audit.map((record, i) => {
          const forged = i === bad && frame >= FORGE;
          const outcome = forged ? (record.outcome === "AUTO" ? "EXCEPTION" : "AUTO") : record.outcome;
          return (
            <div key={record.hash} style={{ ...fadeUp(frame, RECORD_AT(i)), border: "1px solid",
              borderColor: forged ? "var(--bad)" : "var(--line)", borderRadius: 11,
              background: forged ? "var(--bad-soft)" : "var(--soft)", padding: "9px 14px" }}>
              <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
                <span className="muted mono small">{i + 1}</span>
                <span className="mono strong">{record.bank_txn_id}</span>
                <span className="code" style={forged ? { color: "var(--bad)", fontWeight: 700 } : undefined}>
                  {outcome}{forged ? "  edited by hand" : ""}
                </span>
                <span className="mono small right">hash {record.hash!.slice(0, 10)}</span>
              </div>
              <div className="muted mono small" style={{ display: "flex", gap: 6, alignItems: "center",
                justifyContent: "flex-end", marginTop: 3 }}>
                <Link2 size={12} />
                previous {record.prev_hash!.slice(0, 10)}
              </div>
            </div>
          );
        })}
        <div className="memo" style={{ marginTop: 6, fontSize: 13, height: 66,
          opacity: ramp(frame, TERMINAL, TERMINAL + 8) }}>
          <div><span style={{ color: "#45e0a8" }}>$ </span>{command}</div>
          <div style={{ ...popStyle(frame, BROKEN), transformOrigin: "left", color: "#ff9d93",
            marginTop: 4 }}>
            audit.jsonl: BROKEN at line {data.forgedBreaksAt}
          </div>
        </div>
      </Stage>
      <Sfx at={0} name="whoosh" volume={0.35} />
      {data.audit.map((record, i) => <Sfx key={record.hash} at={RECORD_AT(i)} name="pop" volume={0.35} />)}
      <Sfx at={FORGE} name="blip" volume={0.75} />
      <Ticks from={TYPE_AT} to={TYPE_AT + Math.ceil(COMMAND.length / RATE)} every={2} volume={0.45} />
      <Sfx at={BROKEN} name="thud" volume={0.85} />
    </AbsoluteFill>
  );
}
