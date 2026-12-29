import { useCallback, useEffect, useState } from "react";
import Account from "./Account.jsx";
import AttackLab from "./AttackLab.jsx";
import Investigator from "./Investigator.jsx";
import Overview from "./Overview.jsx";
import SignIn from "./SignIn.jsx";

const VIEWS = [
  ["overview", "Overview"],
  ["bank", "Bank"],
  ["investigator", "Investigator"],
  ["attacks", "Attack lab"],
];

function currentView() {
  const name = window.location.hash.slice(1);
  return VIEWS.some(([id]) => id === name) ? name : "overview";
}

export default function App() {
  const [view, setView] = useState(currentView);
  const [session, setSession] = useState(null);
  const [reviewer, setReviewer] = useState("");
  const signOut = useCallback(() => setSession(null), []);

  useEffect(() => {
    const follow = () => {
      setView(currentView());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, []);

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <a className="brand" href="#overview">
            <img src="/shield.svg" alt="" width="34" height="34" />
            <span>
              <strong>TraceShield</strong>
              <small>Stop the theft. Trace the rest.</small>
            </span>
          </a>
          <nav>
            {VIEWS.map(([id, label]) => (
              <a key={id} href={`#${id}`} aria-current={view === id ? "page" : undefined}>
                {label}
              </a>
            ))}
          </nav>
        </div>
      </header>

      <main>
        {view === "overview" && <Overview />}
        {view === "bank" &&
          (session ? (
            <Account session={session} onSignOut={signOut} />
          ) : (
            <SignIn onSignedIn={setSession} />
          ))}
        {view === "investigator" && <Investigator token={reviewer} onToken={setReviewer} />}
        <div hidden={view !== "attacks"}>
          <AttackLab />
        </div>
      </main>

      <footer>All banks, accounts and money shown here are simulated.</footer>
    </>
  );
}
