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
export const getAccount = (token) => read("/api/bank/account", { token });
export const getPayees = (token) => read("/api/bank/payees", { token });
export const getTransfers = (token) => read("/api/bank/transfers", { token });
export const createIntent = (token, payment) => send("/api/bank/intents", token, payment);
export const addPayee = (token, accountNumber) =>
  send("/api/bank/payees", token, { account_number: accountNumber });
export const registerDevice = (token, publicKey) =>
  send("/api/bank/devices", token, { public_key: publicKey });
export const authorize = (body) => request("/api/authorizations", { method: "POST", body });
