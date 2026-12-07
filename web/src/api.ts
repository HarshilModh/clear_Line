// The server decides everything. This file only asks for results and sends choices.

export type Outcome = "AUTO" | "EXCEPTION" | "HUMAN" | "NOT_RUN";

export interface Line {
  id: string;
  date: string;
  amount: string;
  amount_cents: number;
  payer: string;
  memo: string;
  method: string;
}

export interface Row extends Line {
  outcome: Outcome;
  tier: number | null;
  reason: string | null;
  invoice_ids: string[];
}

export interface Invoice {
  id: string;
  customer_id: string;
  customer: string;
  amount: string;
  amount_cents: number;
  issue_date: string;
  status: string;
  po: string | null;
}

export interface Check {
  name: string;
  passed: boolean;
  detail: string;
  reason: string | null;
}

export interface Claim {
  invoice_refs: string[];
  po_refs: string[];
  customer_hint: string | null;
  deduction_reason: string | null;
  evidence_spans: string[];
}

export interface Detail {
  line: Line;
  outcome: Outcome;
  tier: number | null;
  reason: string | null;
  checks: Check[];
  evidence: string[];
  claim: Claim | null;
  model_id: string | null;
  prompt_version: string | null;
  idem_key: string | null;
  invoice_ids: string[];
  invoices: Invoice[];
  adjustment: { kind: string; amount: string } | null;
  resolve: {
    suggested_customer_id: string | null;
    customers: { id: string; name: string; may_pay: string[] }[];
    open_invoices: Invoice[];
  } | null;
}

export interface Summary {
  lines: number;
  auto: number;
  human: number;
  exceptions: number;
  not_run: number;
  by_tier: Record<string, number>;
  by_reason: Record<string, number>;
  ledger: { decisions: number; applications: number; open_invoices: number };
  audit: { ok: boolean; bad_line: number | null; records: number };
  model: { mode: string; model_id: string | null; recorded_answers: number };
  learned: { aliases: number; rules: number };
}

export interface Score {
  cases: string;
  mode: string;
  lines: number;
  wrong_auto: string[];
  traps: number;
  traps_caught: number;
  should_auto: number;
  correct_auto: number;
  right_reason: number;
  model_lines: number;
  api_calls: number;
  cache_hits: number;
  average_input_tokens: number;
  automation_rate: number;
}

export interface Evaluation {
  model_id: string | null;
  warning: string | null;
  scores: Score[];
}

export interface RunResult {
  new_writes: number;
  decided: number;
  skipped: number;
}

export interface Resolution {
  learned_alias: string | null;
  learned_rule: boolean;
  next_run: string;
}

async function request<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(
    `/api/${path}`,
    body === undefined
      ? undefined
      : {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(body),
        },
  ).catch(() => {
    // fetch only fails like this when nothing answers at all.
    throw new Error(
      "The app server is not running. Start it with: uv run --offline python demo.py",
    );
  });
  if (!response.ok) {
    const problem = await response.json().catch(() => null);
    throw new Error(
      typeof problem?.detail === "string" ? problem.detail : `request failed (${response.status})`,
    );
  }
  return response.json() as Promise<T>;
}

export const api = {
  summary: () => request<Summary>("summary"),
  decisions: () => request<Row[]>("decisions"),
  detail: (id: string) => request<Detail>(`decisions/${id}`),
  evaluation: () => request<Evaluation>("eval"),
  run: (fresh: boolean) => request<RunResult>("run", { fresh }),
  reset: () => request<{ ok: boolean }>("reset", {}),
  resolve: (id: string, invoice_ids: string[], customer_id: string) =>
    request<Resolution>(`exceptions/${id}/resolve`, { invoice_ids, customer_id }),
};
