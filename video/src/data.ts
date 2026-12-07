// Written by scripts/export_data.py from a real run. Nothing here is typed by hand.
import raw from "./data.json";

export interface Row {
  id: string; date: string; amount: string; amount_cents: number; payer: string; memo: string;
  method: string; outcome: string; tier: number | null; reason: string | null;
}

export const data = raw;
export const rows = raw.rows as Row[];
export const row = (id: string) => rows.find((r) => r.id === id)!;
export const scores = raw.evaluation.scores.filter((s) => s.cases === "Labeled");
