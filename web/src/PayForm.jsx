import { useState } from "react";
import { authorize, createIntent } from "./api.js";
import { forgetDevice, getDevice, signIntent } from "./device.js";
import { money, sentence, toPaise } from "./format.js";

function fraudWarning(banks) {
  if (!banks) return "";
  const who = banks === 1 ? "1 bank has" : `${banks} banks have`;
  return `${who} reported this account for fraud.`;
}

export default function PayForm({ session, account, payees, onPaid, onSignOut }) {
  const [receiver, setReceiver] = useState("");
  const [amount, setAmount] = useState("");
  const [payment, setPayment] = useState(null);
  const [pin, setPin] = useState("");
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);

  function finish(tone, text) {
    setPayment(null);
    setPin("");
    setNotice({ tone, text });
  }

  function cancel() {
    setPayment(null);
    setPin("");
    setNotice(null);
  }

  async function run(action) {
    setBusy(true);
    setNotice(null);
    try {
      await action();
    } catch (failure) {
      if (failure.status === 401) onSignOut();
      else if (failure.status === 403) finish("bad", `Payment blocked: ${failure.message}`);
      else finish("bad", sentence(failure.message));
    } finally {
      setBusy(false);
    }
  }

  async function requestIntent(paise) {
    const ask = async () => {
      const device = await getDevice(session);
      const intent = await createIntent(session.token, {
        to_account: receiver,
        amount_paise: paise,
        device_id: device.id,
      });
      return { device, intent };
    };
    try {
      return await ask();
    } catch (failure) {
      if (failure.message !== "unknown device") throw failure;
      await forgetDevice(session.name);
      return ask();
    }
  }

  function review(event) {
    event.preventDefault();
    const paise = toPaise(amount);
    if (!paise) {
      setNotice({ tone: "bad", text: "Enter an amount such as 500 or 500.50" });
      return;
    }
    run(async () => {
      const { device, intent } = await requestIntent(paise);
      const matches =
        intent.from_account === account.number &&
        intent.to_account === receiver &&
        intent.amount_paise === paise &&
        intent.device_id === device.id;
      if (matches) setPayment({ device, intent });
      else finish("bad", "The payment request does not match what you entered. Nothing was signed.");
    });
  }

  async function submit(request) {
    let response;
    try {
      response = await authorize(request);
    } catch (failure) {
      if (failure.message !== "wrong PIN") throw failure;
      setPin("");
      setPayment(({ device, intent }) => ({ device, intent }));
      setNotice({ tone: "bad", text: "Wrong PIN. Try again." });
      return;
    }
    const { status, data } = response;
    if (status === 202 && data.status === "confirm_required") {
      setPayment((current) => ({
        ...current,
        pending: request,
        warning: fraudWarning(data.reported_by_banks),
      }));
    } else if (status === 202) {
      const warning = fraudWarning(data.reported_by_banks);
      finish("warn", `Payment held for review. No money has moved. ${warning}`);
    } else {
      finish("good", `Sent ${money(data.amount_paise)} to ${data.to_account}`);
      setReceiver("");
      setAmount("");
      await onPaid();
    }
  }

  function pay(event) {
    event.preventDefault();
    run(async () => {
      const signature = await signIntent(payment.device, payment.intent);
      await submit({ intent: payment.intent, signature, pin });
    });
  }

  const sendAnyway = () => run(() => submit({ ...payment.pending, confirmed: true }));

  return (
    <section className="card">
      <h2>Send money</h2>
      {notice && (
        <p className={`notice ${notice.tone}`} role="alert">
          {notice.text}
        </p>
      )}

      {!payment && (
        <form onSubmit={review}>
          <label>
            Payee
            <select value={receiver} onChange={(event) => setReceiver(event.target.value)} required>
              <option value="">Choose a payee</option>
              {payees.map((payee) => (
                <option key={payee.account_number}>{payee.account_number}</option>
              ))}
            </select>
          </label>
          <label>
            Amount in rupees
            <input
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
              inputMode="decimal"
              required
            />
          </label>
          <button disabled={busy}>Review payment</button>
        </form>
      )}

      {payment && !payment.pending && (
        <form onSubmit={pay}>
          <p>Check the details before you sign.</p>
          <dl>
            <dt>From</dt>
            <dd>{payment.intent.from_account}</dd>
            <dt>To</dt>
            <dd>{payment.intent.to_account}</dd>
            <dt>Amount</dt>
            <dd>{money(payment.intent.amount_paise)}</dd>
          </dl>
          <label>
            PIN
            <input
              type="password"
              value={pin}
              onChange={(event) => setPin(event.target.value)}
              inputMode="numeric"
              pattern="\d{6}"
              maxLength={6}
              title="6 digits"
              autoComplete="off"
              required
            />
          </label>
          <div className="actions">
            <button disabled={busy}>Sign and pay</button>
            <button type="button" className="quiet" onClick={cancel} disabled={busy}>
              Cancel
            </button>
          </div>
        </form>
      )}

      {payment?.pending && (
        <>
          {payment.warning && <p className="notice bad">{payment.warning}</p>}
          <p className="notice warn">
            This payment of {money(payment.intent.amount_paise)} to {payment.intent.to_account} looks
            unusual. Is anyone on a call or in a message telling you to make it? If someone is
            pressuring you, cancel and contact your bank.
          </p>
          <div className="actions">
            <button onClick={sendAnyway} disabled={busy}>
              No, send it
            </button>
            <button className="quiet" onClick={cancel} disabled={busy}>
              Cancel
            </button>
          </div>
        </>
      )}
    </section>
  );
}
