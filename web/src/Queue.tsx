import type { Row } from "./api";
import { Avatar, money, REASONS } from "./words";

/** One card for each payment waiting for a person. */
export default function Queue({ rows, selected, onSelect }: {
  rows: Row[];
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  if (rows.length === 0) {
    return <p className="card blank">Nothing is waiting. Run the bank lines to fill this queue.</p>;
  }
  const held = rows.reduce((sum, r) => sum + r.amount_cents, 0);
  return (
    <>
      <p className="queue-total">
        <strong>{rows.length}</strong> waiting, <strong>{money(held)}</strong> on hold. Nothing was
        written for any of them.
      </p>
      <div className="queue">
        {rows.map((row) => (
          <button
            key={row.id}
            className={row.id === selected ? "ticket selected" : "ticket"}
            onClick={() => onSelect(row.id)}
          >
            <span className="ticket-top">
              <span className="code reason">{row.reason}</span>
              <span className="muted mono small">{row.id}</span>
            </span>
            <span className="ticket-money">{money(row.amount_cents)}</span>
            <span className="payer">
              <Avatar name={row.payer} />
              <span className="strong">{row.payer}</span>
            </span>
            <span className="ticket-memo mono">{row.memo}</span>
            <span className="muted small">{row.reason ? REASONS[row.reason] : ""}</span>
          </button>
        ))}
      </div>
    </>
  );
}
