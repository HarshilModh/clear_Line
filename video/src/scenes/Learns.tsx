import { AbsoluteFill, useCurrentFrame } from "remotion";
import { data, row } from "../data";
import { dollars, fadeUp, popStyle } from "../motion";
import { Stage } from "../parts/Bits";
import Pointer from "../parts/Pointer";
import { type Duck, Sfx } from "../parts/Sound";
import { Caption, Marker } from "../parts/Text";

const line = row("BNK-0031");
const options = data.details["BNK-0031"].resolve!;
const CUSTOMER = "CUST-008";
const customer = options.customers.find((c) => c.id === CUSTOMER)!;
const invoices = options.open_invoices.filter((i) => customer.may_pay.includes(i.customer_id)).slice(0, 3);
const INVOICE = data.learned.invoice_ids[0];

const OPEN = 26;
const CHOOSE = 46;
const TICK = 70;
const APPLY = 94;
const NEXT_RUN = 132;
export const LENGTH = 162;
export const DUCK: Duck = [[APPLY + 2, APPLY + 28]];

export default function Learns() {
  const frame = useCurrentFrame();
  const applied = frame >= APPLY + 4;
  const ruled = frame >= NEXT_RUN;
  return (
    <AbsoluteFill>
      <Caption kicker="Corrections"
        sub="A person picks the invoice and the same checks run. Next time the line matches by rule, with no model call.">
        It learns when<br />
        <Marker at={NEXT_RUN + 2}>you correct it.</Marker>
      </Caption>
      <Stage width={540} scale={1.45} style={{ position: "relative", height: 540 }}>
        <div className="card-head" style={{ margin: 0, height: 24 }}>
          <h2 className="mono">{line.id}</h2>
          {ruled ? (
            <span className="badge tier1" style={popStyle(frame, NEXT_RUN)}>Auto · tier 1</span>
          ) : applied ? (
            <span className="badge person" style={popStyle(frame, APPLY + 4)}>Resolved by a person</span>
          ) : (
            <span className="code reason">NO_CANDIDATE</span>
          )}
        </div>
        <div className="money-block" style={{ height: 56 }}>
          <span className="avatar tint2">GP</span>
          <div>
            <p className="figure">{dollars(line.amount_cents)}</p>
            <p className="muted"><strong className="ink">{line.payer}</strong> · {line.method} · {line.date}</p>
          </div>
        </div>
        <div className="memo" style={{ height: 46 }}>{line.memo}</div>

        <div className="resolve" style={{ marginTop: 0, height: 242, position: "relative" }}>
          <h3 style={{ marginTop: 14 }}>Resolve by hand</h3>
          <label>
            Customer
            <span style={{ flex: 1, height: 34, border: "1px solid var(--line-strong)", borderRadius: 9,
              background: "#fff", display: "flex", alignItems: "center", padding: "0 10px" }}>
              {frame >= CHOOSE ? customer.name : "Choose a customer"}
              <span className="muted" style={{ marginLeft: "auto" }}>▾</span>
            </span>
          </label>
          {frame >= CHOOSE + 3 && (
            <>
              <div className="invoice-list" style={fadeUp(frame, CHOOSE + 3, 8)}>
                {invoices.map((i) => {
                  const ticked = i.id === INVOICE && frame >= TICK;
                  return (
                    <div key={i.id} style={{ display: "flex", gap: 10, alignItems: "center", height: 28 }}>
                      <span style={{ width: 15, height: 15, borderRadius: 4, display: "grid",
                        placeItems: "center", fontSize: 11, color: "#fff",
                        border: "1px solid var(--line-strong)",
                        background: ticked ? "var(--brand)" : "#fff" }}>{ticked ? "✓" : ""}</span>
                      <span className="mono">{i.id}</span>
                      <span className="muted">{i.issue_date}</span>
                      <span className="right">{dollars(i.amount_cents)}</span>
                    </div>
                  );
                })}
              </div>
              <span className="button primary" style={{ opacity: frame >= TICK ? 1 : 0.5 }}>
                Apply this match
              </span>
            </>
          )}
          {frame >= OPEN && frame < CHOOSE && (
            <div className="sheet" style={{ position: "absolute", left: 82, right: 14, top: 80,
              borderRadius: 10, padding: 6, zIndex: 3 }}>
              {["Falcon Crest Robotics Ltd", customer.name, "Harborview Textiles Corp"].map((name) => (
                <div key={name} style={{ padding: "6px 10px", borderRadius: 7,
                  background: name === customer.name && frame >= OPEN + 12 ? "#2f6fe0" : undefined,
                  color: name === customer.name && frame >= OPEN + 12 ? "#fff" : undefined }}>
                  {name}
                </div>
              ))}
            </div>
          )}
        </div>
        <p className="note good" style={popStyle(frame, APPLY + 6)}>
          Applied to {INVOICE}. Learned the bank name “{data.resolution.learned_alias}”. On a fresh run
          it {data.resolution.next_run}.
        </p>
        <Pointer size={0.7}
          stops={[{ at: 0, x: 470, y: 480 }, { at: OPEN - 3, x: 330, y: 244 },
            { at: OPEN + 3, x: 330, y: 244 }, { at: CHOOSE - 4, x: 230, y: 319 },
            { at: CHOOSE + 6, x: 230, y: 319 }, { at: TICK - 3, x: 47, y: 310 },
            { at: TICK + 6, x: 47, y: 310 }, { at: APPLY - 3, x: 108, y: 376 },
            { at: APPLY + 10, x: 108, y: 376 }, { at: 124, x: 440, y: 505 }]}
          clicks={[OPEN, CHOOSE, TICK, APPLY]} />
      </Stage>
      <Sfx at={0} name="whoosh" volume={0.35} />
      {[OPEN, CHOOSE, TICK, APPLY].map((at) => <Sfx key={at} at={at} name="click" volume={0.85} />)}
      <Sfx at={APPLY + 4} name="chime" volume={0.75} />
      <Sfx at={NEXT_RUN} name="pop" volume={0.6} />
    </AbsoluteFill>
  );
}
