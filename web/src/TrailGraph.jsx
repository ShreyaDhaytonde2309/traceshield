import { CASH_ACCOUNT, accountName, shortMoney } from "./format.js";

const WIDTH = 156;
const HEIGHT = 66;
const GAP = 92;
const SPACE = 20;
const MARGIN = 8;

const STATES = {
  victim: { label: "Victim", color: "#5b6675" },
  cash: { label: "✕ Withdrawn as cash", color: "#dc3c3d" },
  held: { label: "‖ Held", color: "#fbb315" },
  confirmed: { label: "! Confirmed mule", color: "#dc3c3d" },
  released: { label: "✓ Released", color: "#0aac23" },
  expired: { label: "Hold expired", color: "#9aa3ae" },
  untagged: { label: "Not held", color: "#f18a59" },
  passed: { label: "Money passed on", color: "#9aa3ae" },
};

function layout(trail) {
  const depth = new Map([[trail.victim_account, 0]]);
  const accounts = [trail.victim_account];
  for (const account of accounts) {
    for (const edge of trail.edges) {
      if (edge.from_account === account && !depth.has(edge.to_account)) {
        depth.set(edge.to_account, depth.get(account) + 1);
        accounts.push(edge.to_account);
      }
    }
  }
  const columns = [];
  for (const account of accounts) (columns[depth.get(account)] ??= []).push(account);
  const tallest = Math.max(...columns.map((column) => column.length));
  const height = tallest * (HEIGHT + SPACE) - SPACE + MARGIN * 2;
  const width = columns.length * (WIDTH + GAP) - GAP + MARGIN * 2;
  const places = new Map();
  columns.forEach((column, across) => {
    const used = column.length * (HEIGHT + SPACE) - SPACE;
    column.forEach((account, down) => {
      places.set(account, {
        x: MARGIN + across * (WIDTH + GAP),
        y: (height - used) / 2 + down * (HEIGHT + SPACE),
      });
    });
  });
  return { accounts, places, width, height };
}

function describe(trail, account) {
  if (account === trail.victim_account) {
    return { amount: `${shortMoney(trail.amount_paise)} taken`, state: STATES.victim };
  }
  if (account === CASH_ACCOUNT) {
    return { amount: shortMoney(trail.cashed_out_paise), state: STATES.cash };
  }
  const paise = trail.holdings.find((item) => item.account === account)?.tagged_paise ?? 0;
  const tag = trail.tags.find((item) => item.account_number === account);
  const state = STATES[tag?.status] ?? (paise ? STATES.untagged : STATES.passed);
  return { amount: shortMoney(paise), state };
}

function Edge({ edge, places, largest }) {
  const from = places.get(edge.from_account);
  const to = places.get(edge.to_account);
  const startX = from.x + WIDTH;
  const startY = from.y + HEIGHT / 2;
  const endX = to.x;
  const endY = to.y + HEIGHT / 2;
  const middle = (startX + endX) / 2;
  const amount = shortMoney(edge.tagged_paise);
  return (
    <g>
      <title>{`${accountName(edge.from_account)} to ${accountName(edge.to_account)}: ${amount}`}</title>
      <path
        d={`M${startX} ${startY}C${middle} ${startY} ${middle} ${endY} ${endX - 6} ${endY}`}
        className="edge"
        strokeWidth={1.5 + (4 * edge.tagged_paise) / largest}
      />
      <path d={`M${endX} ${endY}l-8 -5v10z`} className="arrow" />
      <text x={middle} y={(startY + endY) / 2 - 6} className="edge-label">
        {amount}
      </text>
    </g>
  );
}

export default function TrailGraph({ trail }) {
  const { accounts, places, width, height } = layout(trail);
  const largest = Math.max(...trail.edges.map((edge) => edge.tagged_paise));
  return (
    <div className="graph">
      <svg width={width} height={height} role="img" aria-label="Path of the reported money">
        {trail.edges.map((edge) => (
          <Edge
            key={`${edge.from_account}-${edge.to_account}`}
            edge={edge}
            places={places}
            largest={largest}
          />
        ))}
        {accounts.map((account) => {
          const { x, y } = places.get(account);
          const { amount, state } = describe(trail, account);
          return (
            <g key={account} transform={`translate(${x} ${y})`}>
              <title>{`${accountName(account)}, ${amount}, ${state.label}`}</title>
              <rect width={WIDTH} height={HEIGHT} rx="8" className="node" />
              <rect x="6" y="8" width="4" height={HEIGHT - 16} rx="2" fill={state.color} />
              <text x="18" y="20" className="node-account">
                {accountName(account)}
              </text>
              <text x="18" y="39" className="node-amount">
                {amount}
              </text>
              <text x="18" y="56" className="node-state">
                {state.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
