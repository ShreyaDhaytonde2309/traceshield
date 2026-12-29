import { addPayee, attempt, createIntent, getAccount, signIn } from "./api.js";
import { createDevice, signIntent } from "./device.js";
import { money } from "./format.js";

const RECEIVER = "100000000002";
const STRANGER = "200000000002";
const SCAMMER = "200000000004";

async function authorize(body) {
  const reply = await attempt("/api/authorizations", body);
  if (reply.message === "wrong PIN" || reply.message === "PIN locked") {
    throw new Error(reply.message);
  }
  return reply;
}

async function actor(name, password) {
  const { token } = await signIn(name, password);
  const device = await createDevice(token);

  async function prepare(receiver, paise) {
    await addPayee(token, receiver);
    const intent = await createIntent(token, {
      to_account: receiver,
      amount_paise: paise,
      device_id: device.id,
    });
    return { intent, signature: await signIntent(device, intent) };
  }

  return { token, prepare };
}

const answer = (reply) =>
  `Server answered ${reply.status}: ${reply.message ?? reply.data?.status ?? "accepted"}`;

const banks = (count) => (count === 1 ? "1 bank has" : `${count} banks have`);

export const ATTACKS = [
  {
    id: "tamper",
    tag: "Tampering",
    title: "Change the receiver after signing",
    story: "Malware swaps the receiver after the customer has signed.",
    expected: "Blocked",
    async run({ password, pin }) {
      const asha = await actor("asha", password);
      const signed = await asha.prepare(RECEIVER, 50000);
      const intent = { ...signed.intent, to_account: STRANGER };
      const reply = await authorize({ ...signed, intent, pin, confirmed: true });
      return {
        stopped: reply.status === 403,
        lines: [`Signed for ${RECEIVER}, sent with ${STRANGER}.`, answer(reply)],
      };
    },
  },
  {
    id: "replay",
    tag: "Replay",
    title: "Send the same signed payment twice",
    story: "An attacker captures a real payment and sends it again.",
    expected: "Refused the second time",
    async run({ password, pin }) {
      const asha = await actor("asha", password);
      const signed = await asha.prepare(RECEIVER, 10000);
      const request = { ...signed, pin, confirmed: true };
      const first = await authorize(request);
      if (first.status !== 200) {
        return { stopped: false, lines: ["The first payment did not settle.", answer(first)] };
      }
      const second = await authorize(request);
      return {
        stopped: second.status === 409,
        lines: ["The first payment of ₹100 settled.", answer(second)],
      };
    },
  },
  {
    id: "bypass",
    tag: "Bypass",
    title: "Skip the guard and call the bank network",
    story: "A compromised bank service sends a payment straight to settlement.",
    expected: "Refused",
    async run({ password }) {
      const asha = await actor("asha", password);
      const { intent, signature } = await asha.prepare(STRANGER, 500000);
      const reply = await attempt("/api/settlements", {
        intent,
        outcome: "allow",
        valid_until: intent.expires_at,
        device_signature: signature,
        guard_signature: signature,
      });
      return {
        stopped: reply.status === 403,
        lines: ["Sent without a guard approval.", answer(reply)],
      };
    },
  },
  {
    id: "stolen",
    tag: "Account takeover",
    title: "Stolen password and PIN",
    story: "A thief signs in from a new device and sends ₹25,000 to a stranger.",
    expected: "Held for review",
    async run({ password, pin }) {
      const thief = await actor("asha", password);
      const signed = await thief.prepare(STRANGER, 2500000);
      const reply = await authorize({ ...signed, pin, confirmed: true });
      const held = reply.data?.status === "held";
      return {
        stopped: held,
        label: reply.data?.status === "confirm_required" ? "Only warned" : undefined,
        lines: [held ? "No money moved. A reviewer must decide." : answer(reply)],
      };
    },
  },
  {
    id: "panic",
    tag: "Coercion",
    title: "Forced to pay, customer enters the panic PIN",
    story: "Someone stands over the customer and demands a transfer.",
    expected: "Looks sent, receiver gets nothing",
    async run({ password, panicPin }) {
      const receiver = await signIn("ravi", password);
      const before = (await getAccount(receiver.token)).balance_paise;
      const asha = await actor("asha", password);
      const signed = await asha.prepare(RECEIVER, 100000);
      const reply = await authorize({ ...signed, pin: panicPin, confirmed: false });
      if (reply.status !== 200) return { stopped: false, lines: [answer(reply)] };
      const after = (await getAccount(receiver.token)).balance_paise;
      return {
        stopped: after === before,
        lines: [
          `The payer's screen says: sent ${money(100000)}.`,
          `The receiver's balance changed by ${money(after - before)}.`,
        ],
      };
    },
  },
  {
    id: "scam",
    tag: "Scam",
    title: "Victim is talked into paying a scammer",
    story: "A caller persuades the customer to ignore the warning and send ₹5,000.",
    expected: "Warning, then the money moves. Report it on the Investigator screen.",
    async run({ password, pin }) {
      const victim = await actor("sunil", password);
      const signed = await victim.prepare(SCAMMER, 500000);
      const request = { ...signed, pin, confirmed: false };
      let reply = await authorize(request);
      const lines = [];
      if (reply.data?.status === "confirm_required") {
        lines.push("The customer saw a warning and chose to send anyway.");
        reply = await authorize({ ...request, confirmed: true });
      }
      if (reply.data?.status === "held") {
        const count = reply.data.reported_by_banks;
        lines.push(count ? `Held. ${banks(count)} reported this account.` : "Held for review.");
        return { stopped: true, lines };
      }
      lines.push(reply.status === 200 ? `${money(500000)} reached ${SCAMMER}.` : answer(reply));
      return { stopped: false, lines };
    },
  },
  {
    id: "repeat",
    tag: "Shared alert",
    title: "Another customer pays the same scammer",
    story: "Run this after an investigator confirms the scammer's account.",
    expected: "Stopped by the shared alert",
    async run({ password, pin }) {
      const other = await actor("meera", password);
      const signed = await other.prepare(SCAMMER, 50000);
      const reply = await authorize({ ...signed, pin, confirmed: false });
      const count = reply.data?.reported_by_banks ?? 0;
      if (count) {
        return {
          stopped: true,
          lines: [`${banks(count)} reported this account. No money has moved.`],
        };
      }
      return {
        stopped: false,
        label: reply.status === 200 ? undefined : "Not reported yet",
        lines: ["No bank has reported this account yet.", answer(reply)],
      };
    },
  },
];
