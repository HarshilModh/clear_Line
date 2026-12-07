// App frame: sidebar, header and page area.
// Layout adapted from the "Dashboard Shell" component by isaiahbjork on 21st.dev.

import {
  FlaskConical, Landmark, LayoutDashboard, Play, RefreshCw, RotateCcw, ShieldAlert, ShieldCheck,
  TriangleAlert,
} from "lucide-react";
import type { ReactNode } from "react";
import type { Summary } from "./api";

export type Page = "overview" | "lines" | "exceptions" | "evaluation";

export const PAGES: Record<Page, { label: string; icon: typeof Landmark }> = {
  overview: { label: "Overview", icon: LayoutDashboard },
  lines: { label: "Bank lines", icon: Landmark },
  exceptions: { label: "Exceptions", icon: TriangleAlert },
  evaluation: { label: "Evaluation", icon: FlaskConical },
};

function Mark() {
  return (
    <span className="mark" aria-hidden="true">
      <svg viewBox="0 0 20 20" width="18" height="18" fill="none">
        <path d="M3 10.5l4.2 4.2L17 5" stroke="currentColor" strokeWidth="2.6"
          strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}

function Status({ summary }: { summary: Summary }) {
  const { audit, model, ledger } = summary;
  return (
    <div className="status-card">
      <div className={audit.ok ? "status-line good-text" : "status-line bad-text"}>
        {audit.ok ? <ShieldCheck size={15} /> : <ShieldAlert size={15} />}
        {audit.ok ? "Audit chain intact" : `Audit broken at ${audit.bad_line}`}
      </div>
      <dl>
        <div><dt>Audit records</dt><dd>{audit.records}</dd></div>
        <div><dt>Ledger writes</dt><dd>{ledger.decisions}</dd></div>
        <div><dt>Model</dt><dd>{model.mode === "replay" ? "offline replay" : model.mode}</dd></div>
      </dl>
      <p>
        {model.recorded_answers
          ? `${model.recorded_answers} recorded answers from ${model.model_id}`
          : "No recorded model answers"}
      </p>
    </div>
  );
}

export default function Shell({
  page, onNavigate, waiting, summary, busy, confirmReset, onRun, onReset, onBlurReset, children,
}: {
  page: Page;
  onNavigate: (page: Page) => void;
  waiting: number;
  summary: Summary | null;
  busy: boolean;
  confirmReset: boolean;
  onRun: (fresh: boolean) => void;
  onReset: () => void;
  onBlurReset: () => void;
  children: ReactNode;
}) {
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <Mark />
          <div>
            <strong>clear_Line</strong>
            <span>Cash application</span>
          </div>
        </div>
        <nav aria-label="Main">
          {(Object.keys(PAGES) as Page[]).map((id) => {
            const { label, icon: Icon } = PAGES[id];
            return (
              <button
                key={id}
                className={page === id ? "nav-item on" : "nav-item"}
                aria-current={page === id ? "page" : undefined}
                onClick={() => onNavigate(id)}
                title={label}
              >
                <Icon size={17} aria-hidden="true" />
                <span className="nav-label">{label}</span>
                {id === "exceptions" && waiting > 0 && <span className="count">{waiting}</span>}
              </button>
            );
          })}
        </nav>
        {summary && <Status summary={summary} />}
      </aside>

      <div className="frame">
        <header className="topbar">
          <div className="crumbs">
            <span>clear_Line</span>
            <span aria-hidden="true">/</span>
            <strong>{PAGES[page].label}</strong>
          </div>
          <div className="actions">
            <button className="button ghost" disabled={busy} onClick={onReset} onBlur={onBlurReset}>
              <RotateCcw size={14} aria-hidden="true" />
              {confirmReset ? "Click again to reset" : "Reset demo"}
            </button>
            <button className="button" disabled={busy} onClick={() => onRun(true)}>
              <RefreshCw size={14} aria-hidden="true" />
              Run on fresh ledger
            </button>
            <button className="button primary" disabled={busy} onClick={() => onRun(false)}>
              <Play size={14} aria-hidden="true" />
              Run
            </button>
          </div>
        </header>
        <main>{children}</main>
      </div>
    </div>
  );
}
