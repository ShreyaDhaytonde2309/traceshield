import { useCallback, useEffect, useState } from "react";
import {
  decideHeld,
  decideTag,
  getCases,
  getHeld,
  getReportable,
  getTrail,
  openCase,
} from "./api.js";
import CaseView from "./CaseView.jsx";
import { money, sentence } from "./format.js";
import Queues from "./Queues.jsx";

function TokenForm({ onToken }) {
  const [value, setValue] = useState("");
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setError("");
    try {
      await getCases(value);
      onToken(value);
    } catch (failure) {
      setError(sentence(failure.message));
    }
  }

  return (
    <form className="card narrow" onSubmit={submit}>
      <p className="eyebrow">Bank staff</p>
      <h2>Investigator sign in</h2>
      <p className="muted">The token is REVIEW_TOKEN in your .env file.</p>
      {error && (
        <p className="notice bad" role="alert">
          {error}
        </p>
      )}
      <label>
        Reviewer token
        <input
          type="password"
          value={value}
          onChange={(event) => setValue(event.target.value)}
          autoComplete="off"
          required
        />
      </label>
      <button>Open dashboard</button>
    </form>
  );
}

function Board({ token, onToken }) {
  const [data, setData] = useState(null);
  const [caseId, setCaseId] = useState(null);
  const [trail, setTrail] = useState(null);
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);
  const [panel, setPanel] = useState(null);

  const fail = useCallback(
    (failure) => {
      if (failure.status === 401) onToken("");
      else setNotice({ tone: "bad", text: sentence(failure.message) });
    },
    [onToken],
  );

  const load = useCallback(
    async (wanted) => {
      try {
        const [held, cases, reportable] = await Promise.all([
          getHeld(token),
          getCases(token),
          getReportable(token),
        ]);
        const chosen = wanted ?? cases[0]?.id ?? null;
        setData({ held, cases, reportable });
        setTrail(chosen === null ? null : await getTrail(token, chosen));
        setCaseId(chosen);
      } catch (failure) {
        fail(failure);
      }
    },
    [token, fail],
  );

  useEffect(() => {
    load(null);
  }, [load]);

  async function run(action) {
    setBusy(true);
    setNotice(null);
    let next = caseId;
    try {
      next = (await action()) ?? caseId;
    } catch (failure) {
      fail(failure);
    }
    await load(next);
    setBusy(false);
  }

  const review = (paymentId, action) =>
    run(async () => {
      await decideHeld(token, paymentId, action);
    });

  const report = (transferId) =>
    run(async () => {
      const opened = await openCase(token, transferId);
      setNotice({ tone: "good", text: `Case ${opened.id} opened. The traced money is now held.` });
      setPanel("cases");
      return opened.id;
    });

  const decide = (action, account) =>
    run(async () => {
      const result = await decideTag(token, caseId, action, account);
      if (result.ledger === "unavailable") {
        setNotice({
          tone: "warn",
          text: "Saved, but the shared ledger is unreachable, so alerts were not updated.",
        });
      } else {
        const done = action === "confirm" ? "confirmed and reported to the ledger" : "released";
        setNotice({ tone: "good", text: `Account ${account} ${done}.` });
      }
    });

  if (!data) return <p className="card">{notice?.text ?? "Loading the dashboard"}</p>;

  const shown = panel ?? (data.cases.length ? "cases" : "queue");

  return (
    <>
      <div className="page-head">
        <div>
          <p className="eyebrow">Fraud desk</p>
          <h1>Investigator</h1>
          <p className="muted">
            Review held payments, trace reported money and decide what stays held.
          </p>
        </div>
        <button className="quiet" onClick={() => run(async () => null)} disabled={busy}>
          Refresh
        </button>
      </div>

      <div className="segments">
        <button aria-pressed={shown === "queue"} onClick={() => setPanel("queue")}>
          Review queue <span className="count">{data.held.length}</span>
        </button>
        <button aria-pressed={shown === "cases"} onClick={() => setPanel("cases")}>
          Cases <span className="count">{data.cases.length}</span>
        </button>
      </div>

      {notice && (
        <p className={`notice ${notice.tone}`} role="status">
          {notice.text}
        </p>
      )}

      {shown === "queue" && (
        <Queues
          held={data.held}
          reportable={data.reportable}
          busy={busy}
          onReview={review}
          onReport={report}
        />
      )}

      {shown === "cases" && (
        <>
          {data.cases.length === 0 && (
            <p className="card muted">
              No case is open yet. Open one from a transfer in the review queue.
            </p>
          )}
          <div className="cases">
            {data.cases.map((item) => (
              <button
                key={item.id}
                className={item.id === caseId ? "" : "quiet"}
                aria-pressed={item.id === caseId}
                onClick={() => run(async () => item.id)}
                disabled={busy}
              >
                Case {item.id}: {money(item.amount_paise)}, {item.status}
              </button>
            ))}
          </div>
          {trail && <CaseView token={token} trail={trail} busy={busy} onDecide={decide} />}
        </>
      )}
    </>
  );
}

export default function Investigator({ token, onToken }) {
  if (!token) return <TokenForm onToken={onToken} />;
  return <Board token={token} onToken={onToken} />;
}
