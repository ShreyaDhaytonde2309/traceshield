import { useState } from "react";
import { ATTACKS } from "./attacks.js";
import { sentence } from "./format.js";

const FIELDS = [
  ["password", "Demo password"],
  ["pin", "Demo PIN"],
  ["panicPin", "Demo panic PIN"],
];

function heading(result) {
  if (result.failed) return "Could not run";
  return result.label ?? (result.stopped ? "Stopped" : "Went through");
}

export default function AttackLab() {
  const [secrets, setSecrets] = useState({ password: "", pin: "", panicPin: "" });
  const [results, setResults] = useState({});
  const [running, setRunning] = useState(null);

  const ready = Object.values(secrets).every(Boolean);

  async function launch(attack) {
    setRunning(attack.id);
    let result;
    try {
      result = await attack.run(secrets);
    } catch (failure) {
      result = { failed: true, lines: [sentence(failure.message)] };
    }
    setResults((current) => ({ ...current, [attack.id]: result }));
    setRunning(null);
  }

  const done = Object.values(results).filter((result) => !result.failed);
  const stopped = done.filter((result) => result.stopped).length;

  return (
    <>
      <div className="page-head">
        <div>
          <p className="eyebrow">Live testing</p>
          <h1>Attack lab</h1>
          <p className="muted">Each button attacks the running system with real requests.</p>
        </div>
        <dl className="score">
          <div>
            <dt>Run</dt>
            <dd>
              {done.length} of {ATTACKS.length}
            </dd>
          </div>
          <div>
            <dt>Stopped</dt>
            <dd>{stopped}</dd>
          </div>
        </dl>
      </div>

      <section className="card">
        <h2>Demo sign-in values</h2>
        <p className="muted">Take them from your .env file. They stay in this page.</p>
        <div className="secrets">
          {FIELDS.map(([key, label]) => (
            <label key={key}>
              {label}
              <input
                type="password"
                value={secrets[key]}
                onChange={(event) => setSecrets({ ...secrets, [key]: event.target.value })}
                autoComplete="off"
              />
            </label>
          ))}
        </div>
      </section>

      <div className="attack-grid">
        {ATTACKS.map((attack, index) => {
          const result = results[attack.id];
          return (
            <section className="card attack" key={attack.id}>
              <div className="attack-head">
                <span className="step">{index + 1}</span>
                <span className="eyebrow">{attack.tag}</span>
              </div>
              <h2>{attack.title}</h2>
              <p>{attack.story}</p>
              <p className="muted">Expected: {attack.expected}</p>
              {result && (
                <div
                  className={`notice ${result.failed ? "bad" : result.stopped ? "good" : "warn"}`}
                  role="status"
                >
                  <strong>{heading(result)}</strong>
                  {result.lines.map((line) => (
                    <small key={line}>{line}</small>
                  ))}
                </div>
              )}
              <button onClick={() => launch(attack)} disabled={!ready || running !== null}>
                {running === attack.id ? "Running" : result ? "Run again" : "Run"}
              </button>
            </section>
          );
        })}
      </div>
    </>
  );
}
