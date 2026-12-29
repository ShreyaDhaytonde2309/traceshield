import { money } from "./format.js";

function reason(item) {
  if (item.status === "panic_held") return "Panic PIN used. The money is reserved.";
  if (item.status === "panic_approved") return "Panic PIN used. No money was reserved.";
  if (item.score === null) return item.reason ?? "Held for review";
  return `Risk score ${item.score}: ${item.reasons.join(", ")}`;
}

export default function Queues({ held, reportable, busy, onReview, onReport }) {
  return (
    <div className="columns">
      <section className="card">
        <h2>Held payments</h2>
        {held.length === 0 && <p className="label">Nothing is waiting.</p>}
        <ul className="queue">
          {held.map((item) => {
            const { payload } = item;
            const panic = item.status.startsWith("panic");
            return (
              <li key={payload.payment_id} className="stacked">
                <strong>{money(payload.amount_paise)}</strong>
                <span>
                  {payload.from_account} to {payload.to_account}
                </span>
                <small className={panic ? "alarm" : ""}>{reason(item)}</small>
                <div className="actions">
                  <button onClick={() => onReview(payload.payment_id, "release")} disabled={busy}>
                    Release
                  </button>
                  <button
                    className="quiet"
                    onClick={() => onReview(payload.payment_id, "reject")}
                    disabled={busy}
                  >
                    {panic ? "Return to sender" : "Reject"}
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      </section>

      <section className="card">
        <h2>Report a transfer as fraud</h2>
        {reportable.length === 0 && <p className="label">No transfer is left to report.</p>}
        <ul className="queue">
          {reportable.map((transfer) => (
            <li key={transfer.id}>
              <span>
                <strong>{money(transfer.amount_paise)}</strong>
                <small>
                  {transfer.from_account} to {transfer.to_account}
                </small>
                <small>{new Date(transfer.settled_at).toLocaleString("en-IN")}</small>
              </span>
              <button className="quiet" onClick={() => onReport(transfer.id)} disabled={busy}>
                Open case
              </button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
