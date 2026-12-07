// Page contents that match web/src, with the numbers passed in so they can count up.

import { Check, Play, UserRound } from "lucide-react";
import { data, scores } from "../data";
import { dollars } from "../motion";

const GATE = [
  "Quotes are really in the memo",
  "Invoice exists and is open",
  "Owed by this payer",
  "Amount adds up",
  "Only one reading fits",
  "Not applied before, under limit",
];

export function Proof() {
  const [rules, model] = scores;
  const stats = [
    ["Wrong auto-matches", "0", "A hard test gate", "good"],
    ["Traps held for a person", `${model.traps_caught}/${model.traps}`, "None slipped through", ""],
    ["Matched by rules alone", `${Math.round(rules.automation_rate * 100)}%`,
      `${rules.correct_auto} of ${rules.should_auto} payments`, ""],
    ["Matched with the model", `${Math.round(model.automation_rate * 100)}%`,
      `${model.correct_auto} of ${model.should_auto} payments`, ""],
  ];
  return (
    <section className="card proof">
      {stats.map(([label, value, note, tone]) => (
        <div key={label}>
          <h3>{label}</h3>
          <p className={`figure ${tone}`}>{value}</p>
          <p className="muted small">{note}</p>
        </div>
      ))}
    </section>
  );
}

/** The decision flow. `fill` runs from 0 (before a run) to 1 (all counted). */
export function Flow({ fill, lit = 0 }: { fill: number; lit?: number }) {
  const s = data.summary;
  const sum = (outcome: string) =>
    data.rows.filter((r) => r.outcome === outcome).reduce((t, r) => t + r.amount_cents, 0);
  const total = data.rows.reduce((t, r) => t + r.amount_cents, 0);
  const n = (value: number) => (fill > 0 ? Math.round(value * fill) : "·");
  const tiers = s.by_tier as Record<string, number>;
  const sources = [
    ["tier0", "Exact reference", "Tier 0", tiers["0"]],
    ["tier1", "Rules", "Tier 1", tiers["1"]],
    ["tier2", "Model reads the memo", "Tier 2", tiers["2"]],
  ] as const;
  const shares = [
    ["tier0", "Exact reference", tiers["0"]],
    ["tier1", "Rules", tiers["1"]],
    ["tier2", "Model reads the memo", tiers["2"]],
    ["held", "Held", s.exceptions],
  ] as const;
  return (
    <section className="card flow-card">
      <div className="card-head">
        <h2>How each payment is decided</h2>
        {fill > 0 ? (
          <span className="muted">{s.lines} bank lines</span>
        ) : (
          <span className="button primary"><Play size={14} />Run {s.lines} bank lines</span>
        )}
      </div>
      <div className="flow">
        <div className="stage">
          <h3>Money in</h3>
          <div className="node tall">
            <p className="figure">{s.lines}</p>
            <p className="muted small">payments</p>
            <p className="amount">{dollars(total)}</p>
          </div>
        </div>
        <div className="stage">
          <h3>1. Something proposes</h3>
          {sources.map(([tone, label, tier, count]) => (
            <div key={tone} className={`node source ${tone}`}>
              <div>
                <p className="strong">{label}</p>
                <p className="muted small">{tier}</p>
              </div>
              <p className="mid">{n(count)}</p>
            </div>
          ))}
        </div>
        <div className="stage">
          <h3>2. Code checks it</h3>
          <div className="node gate">
            <p className="mono gate-name">verify.check()</p>
            <ul>
              {GATE.map((line, i) => (
                <li key={line} style={{ opacity: i < lit ? 1 : 0.45 }}>
                  <Check size={13} />
                  {line}
                </li>
              ))}
            </ul>
          </div>
        </div>
        <div className="stage">
          <h3>3. Apply or escalate</h3>
          <div className="node result applied">
            <p className="strong"><Check size={15} /> Written to ledger</p>
            <p className="figure">{n(s.auto)}</p>
            <p className="amount">{dollars(sum("AUTO") * fill)}</p>
          </div>
          <div className="node result waiting">
            <p className="strong"><UserRound size={15} /> Held for a person</p>
            <p className="figure">{n(s.exceptions)}</p>
            <p className="amount">{dollars(sum("EXCEPTION") * fill)}</p>
          </div>
        </div>
      </div>
      <div style={{ visibility: fill > 0 ? "visible" : "hidden" }}>
        <div className="share" style={{ width: `${fill * 100}%` }}>
          {shares.map(([tone, label, count]) => (
            <span key={label} className={tone} style={{ flexGrow: count }} />
          ))}
        </div>
        <ul className="legend">
          {shares.map(([tone, label, count]) => (
            <li key={label}>
              <span className={`swatch ${tone}`} />
              {label} <strong>{n(count)}</strong>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
