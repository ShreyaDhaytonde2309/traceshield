import { useCallback, useEffect, useState } from "react";
import { addPayee, endSession, getAccount, getPayees, getTransfers } from "./api.js";
import { money, sentence } from "./format.js";
import PayForm from "./PayForm.jsx";

export default function Account({ session, onSignOut }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [newPayee, setNewPayee] = useState("");

  const fail = useCallback(
    (failure) => {
      if (failure.status === 401) onSignOut();
      else setError(sentence(failure.message));
    },
    [onSignOut],
  );

  const refresh = useCallback(async () => {
    try {
      const [account, payees, transfers] = await Promise.all([
        getAccount(session.token),
        getPayees(session.token),
        getTransfers(session.token),
      ]);
      setData({ account, payees, transfers });
    } catch (failure) {
      fail(failure);
    }
  }, [session.token, fail]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  function leave() {
    endSession(session.token).catch(() => {});
    onSignOut();
  }

  async function savePayee(event) {
    event.preventDefault();
    setError("");
    try {
      await addPayee(session.token, newPayee);
      setNewPayee("");
      await refresh();
    } catch (failure) {
      fail(failure);
    }
  }

  if (!data) return <p className="card">{error || "Loading your account"}</p>;

  const { number, balance_paise: balance, held_paise: held } = data.account;

  return (
    <>
      <section className="balance-card">
        <div>
          <p>Signed in as {session.name}</p>
          <p className="amount">{money(balance)}</p>
          <p>Account {number}</p>
        </div>
        <button className="on-dark" onClick={leave}>
          Sign out
        </button>
        {held > 0 && (
          <p className="notice warn held">
            {money(held)} is held for review. You can use {money(balance - held)}.
          </p>
        )}
      </section>

      <div className="split">
        <PayForm
          session={session}
          account={data.account}
          payees={data.payees}
          onPaid={refresh}
          onSignOut={onSignOut}
        />

        <div>
          <section className="card">
            <h2>Payees</h2>
            {error && (
              <p className="notice bad" role="alert">
                {error}
              </p>
            )}
            {data.payees.length === 0 && <p className="muted">No payee added yet.</p>}
            <ul>
              {data.payees.map((payee) => (
                <li key={payee.account_number}>{payee.account_number}</li>
              ))}
            </ul>
            <form onSubmit={savePayee}>
              <label>
                New payee account number
                <input
                  value={newPayee}
                  onChange={(event) => setNewPayee(event.target.value)}
                  inputMode="numeric"
                  pattern="\d{12}"
                  maxLength={12}
                  title="12 digits"
                  required
                />
              </label>
              <button className="quiet">Add payee</button>
            </form>
          </section>

          <section className="card">
            <h2>Recent transfers</h2>
            <ul className="history">
              {data.transfers.map((transfer) => {
                const sent = transfer.from_account === number;
                return (
                  <li key={transfer.id}>
                    <span>
                      {sent ? `To ${transfer.to_account}` : `From ${transfer.from_account}`}
                      <small>{new Date(transfer.settled_at).toLocaleString("en-IN")}</small>
                    </span>
                    <strong className={sent ? "out" : "in"}>
                      {sent ? "-" : "+"}
                      {money(transfer.amount_paise)}
                    </strong>
                  </li>
                );
              })}
            </ul>
          </section>
        </div>
      </div>
    </>
  );
}
