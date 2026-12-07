import { Check as Tick, Minus, X } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { api, type Check, type Detail, type Resolution } from "./api";
import { Avatar, Badge, CHECKS, money, REASONS } from "./words";

/** The memo with every quoted piece highlighted. */
function Memo({ text, quotes }: { text: string; quotes: string[] }) {
  const upper = text.toUpperCase();
  const marked = Array<boolean>(text.length).fill(false);
  for (const quote of quotes) {
    const start = quote ? upper.indexOf(quote.toUpperCase()) : -1;
    if (start >= 0) marked.fill(true, start, start + quote.length);
  }
  const parts: ReactNode[] = [];
  for (let i = 0; i < text.length; ) {
    let end = i;
    while (end < text.length && marked[end] === marked[i]) end++;
    const piece = text.slice(i, end);
    parts.push(marked[i] ? <mark key={i}>{piece}</mark> : <span key={i}>{piece}</span>);
    i = end;
  }
  return <div className="memo">{parts}</div>;
}

function Checks({ title, checks }: { title: string; checks: Check[] }) {
  return (
    <>
      <h3>{title}</h3>
      <ul className="checks">
        {checks.map((check, i) => {
          const state = check.passed ? "pass" : check.reason ? "fail" : "skip";
          return (
            <li key={i} className={state}>
              <span className="icon" aria-label={state}>
                {state === "pass" ? <Tick size={12} /> : state === "fail" ? <X size={12} /> :
                  <Minus size={12} />}
              </span>
              <span>
                <strong>{CHECKS[check.name] ?? check.name}</strong>
                <span className="muted small block">{check.detail}</span>
              </span>
            </li>
          );
        })}
      </ul>
    </>
  );
}

function ClaimBox({ detail }: { detail: Detail }) {
  const claim = detail.claim!;
  const memo = detail.line.memo.toUpperCase();
  const said: [string, string][] = [
    ["Invoice numbers", claim.invoice_refs.join(", ")],
    ["Purchase orders", claim.po_refs.join(", ")],
    ["Company named", claim.customer_hint ?? ""],
    ["Reason for paying less", claim.deduction_reason ?? ""],
  ];
  return (
    <div className="claim">
      <h3>What the model claimed <span className="tag">unverified</span></h3>
      <dl>
        {said.filter(([, value]) => value).map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
        <div>
          <dt>Quoted from the memo</dt>
          <dd>
            {claim.evidence_spans.length === 0 && "nothing"}
            {claim.evidence_spans.map((span) => (
              <span key={span} className="quote">
                “{span}”
                {!memo.includes(span.toUpperCase()) && <b className="bad-text"> not in the memo</b>}
              </span>
            ))}
          </dd>
        </div>
      </dl>
    </div>
  );
}

function ResolveForm({ detail, onResolved }: {
  detail: Detail;
  onResolved: (result: Resolution) => void;
}) {
  const options = detail.resolve!;
  const [customerId, setCustomerId] = useState(options.suggested_customer_id ?? "");
  const [chosen, setChosen] = useState<string[]>([]);
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);

  const customer = options.customers.find((c) => c.id === customerId);
  const invoices = options.open_invoices.filter((i) => customer?.may_pay.includes(i.customer_id));
  const total = invoices
    .filter((i) => chosen.includes(i.id))
    .reduce((sum, i) => sum + i.amount_cents, 0);

  async function submit() {
    setBusy(true);
    setProblem("");
    try {
      onResolved(await api.resolve(detail.line.id, chosen, customerId));
    } catch (error) {
      setProblem((error as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="resolve">
      <h3>Resolve by hand</h3>
      <label>
        Customer{" "}
        <select
          value={customerId}
          onChange={(event) => {
            setCustomerId(event.target.value);
            setChosen([]);
          }}
        >
          <option value="">Choose a customer</option>
          {options.customers.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </label>
      {customer && (
        <>
          <div className="invoice-list">
            {invoices.map((i) => (
              <label key={i.id}>
                <input
                  type="checkbox"
                  checked={chosen.includes(i.id)}
                  onChange={() =>
                    setChosen(
                      chosen.includes(i.id)
                        ? chosen.filter((id) => id !== i.id)
                        : [...chosen, i.id],
                    )
                  }
                />
                <span className="mono">{i.id}</span>
                <span className="muted">{i.issue_date}</span>
                <span className="right">{money(i.amount_cents)}</span>
              </label>
            ))}
          </div>
          <p className="muted small">
            Selected {money(total)} against a payment of {money(detail.line.amount_cents)}. The same checks still
            run.
          </p>
          <button className="button primary" disabled={busy || chosen.length === 0} onClick={submit}>
            Apply this match
          </button>
        </>
      )}
      {problem && <p className="note warn">Refused. {problem}</p>}
    </div>
  );
}

/** Who proposed, what code found, and what happened. */
function Journey({ detail, checked }: { detail: Detail; checked: Check[] }) {
  const proposer = detail.outcome === "HUMAN"
    ? "A person"
    : detail.claim
      ? "The model"
      : detail.model_id
        ? "No model answer"
        : detail.invoice_ids.length
          ? "Rules"
          : "Nothing";
  const passed = checked.filter((c) => c.passed).length;
  const applied = detail.outcome !== "EXCEPTION";
  const steps = [
    ["Proposed by", proposer, ""],
    ["Checked by code", `${passed} of ${checked.length} passed`, passed < checked.length ? "warn" : "good"],
    ["Result", applied ? "Written to ledger" : "Sent to a person", applied ? "good" : "warn"],
  ];
  return (
    <ol className="path">
      {steps.map(([label, value, tone]) => (
        <li key={label} className={tone}>
          <span>{label}</span>
          <strong>{value}</strong>
        </li>
      ))}
    </ol>
  );
}

export default function DetailPanel({ id, version, onClose, onChanged }: {
  id: string;
  version: number;
  onClose: () => void;
  onChanged: () => void;
}) {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [learned, setLearned] = useState<{ id: string; result: Resolution } | null>(null);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    let current = true;
    api.detail(id).then(
      (found) => current && (setDetail(found), setProblem("")),
      (error: Error) => current && setProblem(error.message),
    );
    return () => {
      current = false;
    };
  }, [id, version]);

  const close = (
    <button className="icon-button" aria-label="Close" onClick={onClose}>
      <X size={16} />
    </button>
  );
  if (problem || !detail || detail.line.id !== id) {
    return (
      <aside className="drawer">
        <div className="drawer-head">
          <span className="muted">{problem || "Loading"}</span>
          {close}
        </div>
      </aside>
    );
  }

  const { line, checks } = detail;
  // A refused model reading starts with what the rules alone had found.
  const split = Boolean(detail.model_id) && detail.outcome === "EXCEPTION" && checks.length > 1;
  const quotes = [...detail.evidence, ...(detail.claim?.evidence_spans ?? [])];

  return (
    <aside className="drawer" aria-label={`Bank line ${line.id}`}>
      <div className="drawer-head">
        <div className="drawer-title">
          <h2 className="mono">{line.id}</h2>
          <Badge outcome={detail.outcome} tier={detail.tier} reason={detail.reason} />
        </div>
        {close}
      </div>
      <div className="drawer-body">
        <div className="money-block">
          <Avatar name={line.payer} />
          <div>
            <p className="figure">{money(line.amount_cents)}</p>
            <p className="muted">
              <strong className="ink">{line.payer}</strong> · {line.method} · {line.date}
            </p>
          </div>
        </div>
        <h3>Bank memo</h3>
        <Memo text={line.memo} quotes={quotes} />
        {detail.outcome !== "NOT_RUN" && (
          <Journey detail={detail} checked={split ? checks.slice(1) : checks} />
        )}
        {detail.reason && <p className="note warn">{REASONS[detail.reason]}. Nothing was written.</p>}
        {learned?.id === id && (
          <p className="note good">
            Applied. Learned{" "}
            {[
              learned.result.learned_alias && `the bank name “${learned.result.learned_alias}”`,
              learned.result.learned_rule && "a rule for this payer, memo and amount",
            ]
              .filter(Boolean)
              .join(" and ") || "nothing new"}
            . On a fresh run it {learned.result.next_run}.
          </p>
        )}

        {detail.invoices.length > 0 && (
          <>
            <h3>{detail.outcome === "EXCEPTION" ? "Proposed, not applied" : "Applied to"}</h3>
            <div className="invoices">
              {detail.invoices.map((i) => (
                <div key={i.id}>
                  <span className="mono strong">{i.id}</span>
                  <span className="muted">{i.customer}</span>
                  <span className="right">{money(i.amount_cents)}</span>
                </div>
              ))}
              {detail.adjustment && (
                <div>
                  <span className="mono">Adjustment</span>
                  <span className="muted">{detail.adjustment.kind}</span>
                  <span className="right">${detail.adjustment.amount}</span>
                </div>
              )}
            </div>
          </>
        )}

        {detail.claim && <ClaimBox detail={detail} />}
        {split ? (
          <>
            <Checks title="What the rules alone found" checks={checks.slice(0, 1)} />
            <Checks title="Checking the model's claim" checks={checks.slice(1)} />
          </>
        ) : (
          checks.length > 0 && <Checks title="Checks run by code" checks={checks} />
        )}

        {detail.resolve && (
          <ResolveForm
            key={id}
            detail={detail}
            onResolved={(result) => {
              setLearned({ id, result });
              onChanged();
            }}
          />
        )}
        <div className="fine mono">
          {detail.idem_key && <p>write key {detail.idem_key.slice(0, 16)}…</p>}
          {detail.model_id && <p>{detail.model_id} · prompt {detail.prompt_version}</p>}
        </div>
      </div>
    </aside>
  );
}
