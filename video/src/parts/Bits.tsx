import { Check, Minus, X } from "lucide-react";
import type { CSSProperties, ReactNode } from "react";

/** The same plain words the app uses for each check. */
export const CHECKS: Record<string, string> = {
  rules: "Rules found a match",
  model: "Model reading",
  evidence_real: "Quoted text is in the memo",
  evidence_supports: "Quote supports the claim",
  invoices_exist: "Invoice exists",
  invoices_open: "Invoice is open",
  belongs_to_payer: "Owed by this payer",
  amount_reconciles: "Amount adds up",
  unique_fit: "Only one reading fits",
  not_applied: "Payment not already applied",
  under_limit: "Under the auto limit",
};

export function CheckRow({ name, detail, state, style }: {
  name: string;
  detail: string;
  state: "pass" | "fail" | "skip";
  style?: CSSProperties;
}) {
  return (
    <li className={state} style={style}>
      <span className="icon">
        {state === "pass" ? <Check size={12} /> : state === "fail" ? <X size={12} /> :
          <Minus size={12} />}
      </span>
      <span>
        <strong>{CHECKS[name] ?? name}</strong>
        <span className="muted small block">{detail}</span>
      </span>
    </li>
  );
}

/** A white panel at the right of a scene, drawn at app size and scaled up. */
export function Stage({ width, scale, children, right = 130, style }: {
  width: number;
  scale: number;
  children: ReactNode;
  right?: number;
  style?: CSSProperties;
}) {
  return (
    <div style={{ position: "absolute", top: 0, bottom: 0, right, display: "flex",
      alignItems: "center" }}>
      <div style={{ width: width * scale, display: "flex", justifyContent: "center" }}>
        <div className="sheet" style={{ width, flex: "none", padding: 24, display: "flex",
          flexDirection: "column", gap: 12, zoom: scale, ...style }}>
          {children}
        </div>
      </div>
    </div>
  );
}
