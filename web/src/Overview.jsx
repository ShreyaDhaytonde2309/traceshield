import { Icon } from "./icons.jsx";

const FLOW = [
  ["Sign", "The customer's device signs the exact receiver and amount."],
  ["Check", "The guard verifies signature and PIN, then scores the risk."],
  ["Enforce", "The bank network moves money only with both approvals."],
  ["Recover", "Reported money is traced, held and flagged for other banks."],
];

const FEATURES = [
  {
    icon: "pen",
    phase: "Prevent",
    title: "Signed payments",
    text: "Change the receiver or amount after signing and the payment is blocked.",
  },
  {
    icon: "gauge",
    phase: "Prevent",
    title: "Risk engine",
    text: "New device, new payee, unusual amount and fraud reports raise the score.",
  },
  {
    icon: "alert",
    phase: "Protect",
    title: "Panic PIN",
    text: "A customer under threat sees a normal success screen while the money is held.",
  },
  {
    icon: "route",
    phase: "Recover",
    title: "Money trail",
    text: "Follows stolen money across accounts and shows where it sits now.",
  },
  {
    icon: "lock",
    phase: "Recover",
    title: "Sticky money",
    text: "Holds only the traced amount. The rest of the account keeps working.",
  },
  {
    icon: "link",
    phase: "Share",
    title: "Shared ledger",
    text: "Banks warn each other with keyed hashes and anchor evidence fingerprints.",
  },
];

const DEMO = [
  ["#attacks", "Attack lab", "Attack the running system and watch each attempt."],
  ["#investigator", "Investigator", "Open the theft case and read the money trail."],
  ["#attacks", "Attack lab", "Let a second customer pay the reported scammer."],
  ["#investigator", "Investigator", "Build the evidence file, then try to change it."],
];

export default function Overview() {
  return (
    <>
      <section className="hero">
        <p className="eyebrow">Banking security prototype</p>
        <h1>Stop the theft. Trace the rest.</h1>
        <p className="lead">
          TraceShield checks every payment before money leaves. When a fraud still gets through, it
          follows the money and holds only the stolen amount.
        </p>
        <div className="actions">
          <a className="button" href="#attacks">
            Run the attacks
          </a>
          <a className="button quiet" href="#investigator">
            Open the fraud desk
          </a>
        </div>
      </section>

      <h2 className="section-title">How one payment is protected</h2>
      <ol className="flow">
        {FLOW.map(([title, text], index) => (
          <li key={title}>
            <span className="step">{index + 1}</span>
            <strong>{title}</strong>
            <p>{text}</p>
          </li>
        ))}
      </ol>

      <h2 className="section-title">What it does</h2>
      <div className="features">
        {FEATURES.map((feature) => (
          <article className="card feature" key={feature.title}>
            <span className="feature-icon">
              <Icon name={feature.icon} />
            </span>
            <p className="eyebrow">{feature.phase}</p>
            <h3>{feature.title}</h3>
            <p>{feature.text}</p>
          </article>
        ))}
      </div>

      <h2 className="section-title">Demo path</h2>
      <ol className="card demo-path">
        {DEMO.map(([href, place, text], index) => (
          <li key={text}>
            <span className="step">{index + 1}</span>
            <span>{text}</span>
            <a href={href}>{place}</a>
          </li>
        ))}
      </ol>
    </>
  );
}
