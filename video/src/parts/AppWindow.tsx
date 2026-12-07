// The product's own screen, built from the same class names and stylesheet as web/src.

import { FlaskConical, Landmark, LayoutDashboard, Play, RefreshCw, RotateCcw, ShieldCheck,
  TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";
import { data } from "../data";
import Logo from "./Logo";

export const WIDTH = 1280;
export const HEIGHT = 760;
const BAR = 38;

const NAV = [
  ["Overview", LayoutDashboard],
  ["Bank lines", Landmark],
  ["Exceptions", TriangleAlert],
  ["Evaluation", FlaskConical],
] as const;

export default function AppWindow({ page, subtitle, ran, children }: {
  page: (typeof NAV)[number][0];
  subtitle: string;
  ran: boolean;
  children: ReactNode;
}) {
  return (
    <div className="sheet" style={{ width: WIDTH, height: HEIGHT, overflow: "hidden",
      borderRadius: 16 }}>
      <div style={{ height: BAR, display: "flex", alignItems: "center", padding: "0 14px", gap: 8,
        background: "#ecedea", borderBottom: "1px solid #dcded8" }}>
        {["#ff5f57", "#febc2e", "#28c840"].map((c) => (
          <span key={c} style={{ width: 12, height: 12, borderRadius: 9, background: c }} />
        ))}
        <span style={{ margin: "0 auto", fontSize: 12, color: "#6a736e", background: "#fff",
          borderRadius: 7, padding: "3px 90px", transform: "translateX(-26px)" }}>
          127.0.0.1:8000
        </span>
      </div>
      <div style={{ height: HEIGHT - BAR }}>
        <div className="app">
          <aside className="sidebar">
            <div className="brand">
              <Logo size={34} />
              <div>
                <strong>clear<em>_</em>Line</strong>
                <span>Cash application</span>
              </div>
            </div>
            <nav>
              {NAV.map(([label, Icon]) => (
                <div key={label} className={label === page ? "nav-item on" : "nav-item"}>
                  <Icon size={17} />
                  <span className="nav-label">{label}</span>
                  {label === "Exceptions" && ran && (
                    <span className="count">{data.summary.exceptions}</span>
                  )}
                </div>
              ))}
            </nav>
            <div className="status-card">
              <div className="status-line good-text">
                <ShieldCheck size={15} />
                Audit chain intact
              </div>
              <dl>
                <div><dt>Audit records</dt><dd>{ran ? data.summary.audit.records : 0}</dd></div>
                <div><dt>Ledger writes</dt><dd>{ran ? data.summary.ledger.decisions : 0}</dd></div>
                <div><dt>Model</dt><dd>offline replay</dd></div>
              </dl>
              <p>
                {data.summary.model.recorded_answers} recorded answers from{" "}
                {data.summary.model.model_id}
              </p>
            </div>
          </aside>
          <div className="frame">
            <header className="topbar">
              <div className="title">
                <h1>{page}</h1>
                <p>{subtitle}</p>
              </div>
              <div className="actions">
                <span className="button ghost"><RotateCcw size={14} />Reset demo</span>
                <span className="button"><RefreshCw size={14} />Run on fresh ledger</span>
                <span className="button primary"><Play size={14} />Run</span>
              </div>
            </header>
            <div className="page">{children}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
