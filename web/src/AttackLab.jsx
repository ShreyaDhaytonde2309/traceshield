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

  return (
    <>
      <section className="card">
        <h2>Attack lab</h2>
        <p className="label">
          Each button attacks the running system with real requests. The values stay in this page.
        </p>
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

      {ATTACKS.map((attack) => {
        const result = results[attack.id];
        return (
          <section className="card attack" key={attack.id}>
            <div>
              <h2>{attack.title}</h2>
              <p>{attack.story}</p>
              <p className="label">Expected: {attack.expected}</p>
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
            </div>
            <button onClick={() => launch(attack)} disabled={!ready || running !== null}>
              {running === attack.id ? "Running" : "Run"}
            </button>
          </section>
        );
      })}
    </>
  );
}
