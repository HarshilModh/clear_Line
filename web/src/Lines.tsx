import type { Row } from "./api";
import { Avatar, Badge, money, REASONS } from "./words";

export type Filter = "all" | "auto" | "model" | "exception" | "human";

const FILTERS: Record<Filter, { label: string; test: (row: Row) => boolean }> = {
  all: { label: "All", test: () => true },
  auto: { label: "Matched", test: (r) => r.outcome === "AUTO" },
  model: { label: "Matched with the model", test: (r) => r.outcome === "AUTO" && r.tier === 2 },
  exception: { label: "Waiting", test: (r) => r.outcome === "EXCEPTION" },
  human: { label: "Resolved", test: (r) => r.outcome === "HUMAN" },
};

export default function Lines({ rows, filter, onFilter, selected, onSelect }: {
  rows: Row[];
  filter: Filter;
  onFilter: (filter: Filter) => void;
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  const shown = rows.filter(FILTERS[filter].test);
  return (
    <section className="card flush">
      <div className="card-head">
        <div className="pills" role="group" aria-label="Filter by result">
          {(Object.keys(FILTERS) as Filter[]).map((id) => (
            <button
              key={id}
              className={filter === id ? "pill on" : "pill"}
              aria-pressed={filter === id}
              onClick={() => onFilter(id)}
            >
              {FILTERS[id].label}
              <span>{rows.filter(FILTERS[id].test).length}</span>
            </button>
          ))}
        </div>
      </div>
      {shown.length === 0 ? (
        <p className="blank">Nothing here yet.</p>
      ) : (
        <div className="scroll">
          <table className="data clickable">
            <thead>
              <tr>
                <th>Line</th>
                <th>Payer and memo</th>
                <th className="optional">Received</th>
                <th className="right">Amount</th>
                <th className="optional">Invoices</th>
                <th>Result</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((row) => (
                <tr
                  key={row.id}
                  className={row.id === selected ? "selected" : ""}
                  onClick={() => onSelect(row.id)}
                >
                  <td>
                    <button className="link mono">{row.id}</button>
                  </td>
                  <td>
                    <div className="payer">
                      <Avatar name={row.payer} />
                      <div>
                        <div className="strong">{row.payer}</div>
                        <div className="muted small">{row.memo}</div>
                      </div>
                    </div>
                  </td>
                  <td className="optional muted">
                    {row.date}
                    <div className="small">{row.method}</div>
                  </td>
                  <td className="right strong">{money(row.amount_cents)}</td>
                  <td className="optional">
                    {row.outcome === "AUTO" || row.outcome === "HUMAN"
                      ? row.invoice_ids.map((id) => <span key={id} className="code">{id}</span>)
                      : <span className="muted">none</span>}
                  </td>
                  <td title={row.reason ? REASONS[row.reason] : undefined}>
                    <Badge outcome={row.outcome} tier={row.tier} reason={row.reason} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
