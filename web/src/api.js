export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, { method = "GET", token, body } = {}) {
  const headers = {};
  if (body) headers["content-type"] = "application/json";
  if (token) headers.authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(path, { method, headers, body: body && JSON.stringify(body) });
  } catch {
    throw new ApiError("cannot reach the server", 0);
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof data?.detail === "string" ? data.detail : "request failed";
    throw new ApiError(detail, response.status);
  }
  return { status: response.status, data };
}

const read = (path, options) => request(path, options).then((result) => result.data);

const send = (path, token, body) => read(path, { method: "POST", token, body });

export const signIn = (name, password) => send("/api/bank/sessions", null, { name, password });
export const endSession = (token) => read("/api/bank/sessions", { method: "DELETE", token });
export const getAccount = (token) => read("/api/bank/account", { token });
export const getPayees = (token) => read("/api/bank/payees", { token });
export const getTransfers = (token) => read("/api/bank/transfers", { token });
export const createIntent = (token, payment) => send("/api/bank/intents", token, payment);
export const addPayee = (token, accountNumber) =>
  send("/api/bank/payees", token, { account_number: accountNumber });
export const registerDevice = (token, publicKey) =>
  send("/api/bank/devices", token, { public_key: publicKey });
export const authorize = (body) => request("/api/authorizations", { method: "POST", body });

export const getHeld = (token) => read("/api/reviews", { token });
export const decideHeld = (token, id, action) => send(`/api/reviews/${id}`, token, { action });
export const getCases = (token) => read("/api/cases", { token });
export const getReportable = (token) => read("/api/cases/reportable", { token });
export const openCase = (token, transferId) =>
  send("/api/cases", token, { transfer_id: transferId });
export const getTrail = (token, id) => read(`/api/cases/${id}/trail`, { token });
export const decideTag = (token, id, action, account) =>
  send(`/api/cases/${id}/review`, token, { action, account_number: account });
export const buildEvidence = (token, id) => send(`/api/cases/${id}/evidence`, token);
export const verifyEvidence = (token, report) => send("/api/evidence/verify", token, { report });

export async function attempt(path, body) {
  try {
    return await request(path, { method: "POST", body });
  } catch (failure) {
    return { status: failure.status, message: failure.message };
  }
}
