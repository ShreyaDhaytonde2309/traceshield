import { useState } from "react";
import { buildEvidence, verifyEvidence } from "./api.js";
import { accountName, money, sentence } from "./format.js";
import TrailGraph from "./TrailGraph.jsx";

const HOLD_LABELS = {
  held: "Held",
  confirmed: "Confirmed",
  released: "Released",
  expired: "Expired",
};

function Stat({ label, paise, tone }) {
  return (
    <div className={`card stat ${tone}`}>
      <p className="label">{label}</p>
      <p className="value">{money(paise)}</p>
    </div>
  );
}

function rows(trail) {
  const accounts = new Set([
    ...trail.holdings.map((item) => item.account),
    ...trail.tags.map((tag) => tag.account_number),
  ]);
  return [...accounts].map((account) => ({
    account,
    holding: trail.holdings.find((item) => item.account === account),
    tag: trail.tags.find((item) => item.account_number === account),
  }));
}

function Evidence({ token, caseId }) {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  async function run(action) {
    setBusy(true);
    try {
      await action();
    } catch (failure) {
      setResult({ tone: "bad", text: sentence(failure.message) });
    } finally {
      setBusy(false);
    }
  }

  const build = () =>
    run(async () => {
      setFile(await buildEvidence(token, caseId));
      setResult(null);
    });

  async function check(report, name) {
    const answer = await verifyEvidence(token, report);
    if (answer.anchored) {
      const moment = new Date(answer.anchored_at * 1000).toLocaleString("en-IN");
      setResult({ tone: "good", text: `${name} matches the ledger, anchored ${moment}.` });
    } else {
      setResult({ tone: "bad", text: `${name} does not match the ledger. It was changed.` });
    }
  }

  const checkOriginal = () => run(() => check(file.report, "This file"));

  const checkAltered = () =>
    run(() => {
      const altered = structuredClone(file.report);
      altered.trail.cashed_out_paise += 100;
      return check(altered, "A copy with the cash amount raised by one rupee");
    });

  function checkUpload(event) {
    const [chosen] = event.target.files;
    event.target.value = "";
    if (!chosen) return;
    run(async () => {
      let report;
      try {
        report = JSON.parse(await chosen.text()).report;
      } catch {
        report = null;
      }
      if (!report) throw new Error("that is not an evidence file");
      await check(report, chosen.name);
    });
  }

  function download() {
    const link = document.createElement("a");
    const content = JSON.stringify(file, null, 2);
    link.href = URL.createObjectURL(new Blob([content], { type: "application/json" }));
    link.download = `evidence-case-${caseId}.json`;
    link.click();
    URL.revokeObjectURL(link.href);
  }

  return (
    <section className="card">
      <h2>Evidence</h2>
      {result && (
        <p className={`notice ${result.tone}`} role="status">
          {result.text}
        </p>
      )}
      {file && (
        <p className="fingerprint">
          Fingerprint <code>{file.fingerprint}</code>
        </p>
      )}
      <div className="actions">
        <button onClick={build} disabled={busy}>
          Build and anchor file
        </button>
        {file && (
          <>
            <button className="quiet" onClick={checkOriginal} disabled={busy}>
              Check file
            </button>
            <button className="quiet" onClick={checkAltered} disabled={busy}>
              Check an altered copy
            </button>
            <button className="quiet" onClick={download} disabled={busy}>
              Download
            </button>
          </>
        )}
      </div>
      <label className="upload">
        Check a saved file
        <input type="file" accept="application/json" onChange={checkUpload} disabled={busy} />
      </label>
    </section>
  );
}

export default function CaseView({ token, trail, busy, onDecide }) {
  const held = trail.tags
    .filter((tag) => tag.status === "held" || tag.status === "confirmed")
    .reduce((total, tag) => total + tag.amount_paise, 0);

  return (
    <>
      <div className="stats">
        <Stat tone="reported" label="Reported stolen" paise={trail.amount_paise} />
        <Stat tone="held" label="Held now" paise={held} />
        <Stat tone="cash" label="Withdrawn as cash" paise={trail.cashed_out_paise} />
        <Stat tone="returned" label="Back with victim" paise={trail.returned_paise} />
      </div>

      <section className="card">
        <h2>Money trail</h2>
        <TrailGraph trail={trail} />
      </section>

      <section className="card">
        <h2>Where the money is</h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Account</th>
                <th>Bank</th>
                <th className="number">Traced there now</th>
                <th className="number">Held</th>
                <th>Hold</th>
                <th>
                  <span className="hidden-label">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows(trail).map(({ account, holding, tag }) => (
                <tr key={account}>
                  <td>{accountName(account)}</td>
                  <td>{holding?.bank_code ?? ""}</td>
                  <td className="number">{money(holding?.tagged_paise ?? 0)}</td>
                  <td className="number">{tag ? money(tag.amount_paise) : ""}</td>
                  <td>
                  <span className={`pill ${tag?.status ?? "none"}`}>
                    {HOLD_LABELS[tag?.status] ?? "Not held"}
                  </span>
                </td>
                  <td className="row-actions">
                    {tag?.status === "held" && (
                      <button onClick={() => onDecide("confirm", account)} disabled={busy}>
                        Confirm
                      </button>
                    )}
                    {(tag?.status === "held" || tag?.status === "confirmed") && (
                      <button
                        className="quiet"
                        onClick={() => onDecide("release", account)}
                        disabled={busy}
                      >
                        Release
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <Evidence key={trail.id} token={token} caseId={trail.id} />
    </>
  );
}
