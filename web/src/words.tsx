// Plain words for the codes the server sends, and the small pieces every screen uses.

import type { Outcome } from "./api";

export const REASONS: Record<string, string> = {
  AMBIGUOUS: "More than one set of invoices fits",
  POSSIBLE_DUPLICATE: "This looks already paid",
  AMOUNT_MISMATCH: "The amount does not add up",
  UNEARNED_DISCOUNT: "Discount taken after the 10 day window",
  OVER_LIMIT: "Too large to apply without a person",
  NO_CANDIDATE: "Nothing explains this payment",
  MODEL_UNVERIFIED: "The model's claim did not check out",
  MODEL_UNAVAILABLE: "The model could not be reached",
};

export const CHECKS: Record<string, string> = {
  payer: "Payer is a known customer",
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

export const money = (cents: number) =>
  (cents / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });

export const count = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

export function Badge({ outcome, tier, reason }: {
  outcome: Outcome;
  tier: number | null;
  reason: string | null;
}) {
  const [tone, text] =
    outcome === "AUTO"
      ? [`tier${tier}`, `Auto · tier ${tier}`]
      : outcome === "HUMAN"
        ? ["person", "Resolved by a person"]
        : outcome === "EXCEPTION"
          ? ["warn", reason ?? "Exception"]
          : ["idle", "Not run"];
  return (
    <span className={`badge ${tone}`}>
      <span className="dot" aria-hidden="true" />
      {text}
    </span>
  );
}

export function Avatar({ name }: { name: string }) {
  const letters = name.split(/\s+/).slice(0, 2).map((word) => word[0]).join("");
  const tint = [...name].reduce((sum, letter) => sum + letter.charCodeAt(0), 0) % 5;
  return (
    <span className={`avatar tint${tint}`} aria-hidden="true">
      {letters}
    </span>
  );
}
