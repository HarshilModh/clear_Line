// Plain words for the codes the server sends.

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

export const TIERS: Record<number, string> = {
  0: "an exact reference and amount",
  1: "rules, with no model",
  2: "the model reading the memo, then code checking it",
};

export function Badge({ outcome, tier, reason }: {
  outcome: Outcome;
  tier: number | null;
  reason: string | null;
}) {
  if (outcome === "AUTO") return <span className="badge good">✓ Auto · tier {tier}</span>;
  if (outcome === "HUMAN") return <span className="badge person">● Resolved by a person</span>;
  if (outcome === "EXCEPTION") return <span className="badge warn">! {reason}</span>;
  return <span className="badge idle">Not run</span>;
}
