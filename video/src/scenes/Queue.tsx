import { AbsoluteFill, useCurrentFrame } from "remotion";
import { rows } from "../data";
import { dollars, glide, popStyle, ramp } from "../motion";
import AppWindow, { HEIGHT, WIDTH } from "../parts/AppWindow";
import Pointer from "../parts/Pointer";
import { Marker, Title } from "../parts/Text";

const WORDS: Record<string, string> = {
  AMBIGUOUS: "More than one set of invoices fits",
  POSSIBLE_DUPLICATE: "This looks already paid",
  AMOUNT_MISMATCH: "The amount does not add up",
  UNEARNED_DISCOUNT: "Discount taken after the 10 day window",
  OVER_LIMIT: "Too large to apply without a person",
  NO_CANDIDATE: "Nothing explains this payment",
  MODEL_UNVERIFIED: "The model's claim did not check out",
};

const held = rows.filter((r) => r.outcome === "EXCEPTION");
const total = held.reduce((sum, r) => sum + r.amount_cents, 0);
const SCROLL = 210;

export default function Queue() {
  const frame = useCurrentFrame();
  const scrolled = ramp(frame, 56, 94, glide);
  return (
    <AbsoluteFill>
      <Title>
        Every held payment has a <Marker at={18}>reason.</Marker>
      </Title>
      <div style={{ position: "absolute", left: (1920 - WIDTH) / 2, top: 182, width: WIDTH,
        height: HEIGHT, transform: "scale(1.15)", transformOrigin: "top center" }}>
        <AppWindow page="Exceptions" ran
          subtitle="Payments that could not be proven. Nothing was written for any of them.">
          <div style={{ height: 646, overflow: "hidden", margin: "-22px -26px 0", padding: "0 26px" }}>
          <div style={{ transform: `translateY(${-SCROLL * scrolled}px)`, display: "flex",
            flexDirection: "column", gap: 14, paddingTop: 22 }}>
            <p className="queue-total">
              <strong>{held.length}</strong> waiting, <strong>{dollars(total)}</strong> on hold.
            </p>
            <div className="queue" style={{ gridTemplateColumns: "repeat(3, minmax(0, 1fr))" }}>
              {held.map((r, i) => (
                <div key={r.id} className="ticket" style={popStyle(frame, 8 + i * 3)}>
                  <span className="ticket-top">
                    <span className="code reason">{r.reason}</span>
                    <span className="muted mono small">{r.id}</span>
                  </span>
                  <span className="ticket-money">{dollars(r.amount_cents)}</span>
                  <span className="strong">{r.payer}</span>
                  <span className="ticket-memo mono">{r.memo}</span>
                  <span className="muted small">{WORDS[r.reason!]}</span>
                </div>
              ))}
            </div>
          </div>
          </div>
        </AppWindow>
        <div style={{ position: "absolute", right: 5, top: 122, width: 8,
          height: 380, borderRadius: 8, background: "#b9bfb6",
          transform: `translateY(${240 * scrolled}px)` }} />
        <Pointer size={0.87}
          stops={[{ at: 0, x: 900, y: 600 }, { at: 52, x: 1269, y: 240 }, { at: 56, x: 1269, y: 240 },
            { at: 94, x: 1269, y: 480 }]}
          holds={[[56, 96]]} />
      </div>
    </AbsoluteFill>
  );
}
