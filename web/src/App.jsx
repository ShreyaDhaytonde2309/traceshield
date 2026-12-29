import { useCallback, useState } from "react";
import Account from "./Account.jsx";
import SignIn from "./SignIn.jsx";

export default function App() {
  const [session, setSession] = useState(null);
  const signOut = useCallback(() => setSession(null), []);

  return (
    <main>
      <header>
        <h1>TraceShield</h1>
        <p>Stop the theft. Trace the rest.</p>
      </header>
      {session ? (
        <Account session={session} onSignOut={signOut} />
      ) : (
        <SignIn onSignedIn={setSession} />
      )}
    </main>
  );
}
