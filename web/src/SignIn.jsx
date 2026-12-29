import { useState } from "react";
import { signIn } from "./api.js";
import { sentence } from "./format.js";

export default function SignIn({ onSignedIn }) {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const user = name.trim().toLowerCase();
    try {
      const { token } = await signIn(user, password);
      onSignedIn({ name: user, token });
    } catch (failure) {
      setError(sentence(failure.message));
      setBusy(false);
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h2>Sign in</h2>
      {error && (
        <p className="notice bad" role="alert">
          {error}
        </p>
      )}
      <label>
        Name
        <input
          value={name}
          onChange={(event) => setName(event.target.value)}
          autoComplete="username"
          required
        />
      </label>
      <label>
        Password
        <input
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          autoComplete="current-password"
          required
        />
      </label>
      <button disabled={busy}>Sign in</button>
    </form>
  );
}
