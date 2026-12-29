import { registerDevice } from "./api.js";

const DATABASE = "traceshield";
const STORE = "devices";

function openDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function withStore(mode, action) {
  const database = await openDatabase();
  return new Promise((resolve, reject) => {
    const request = action(database.transaction(STORE, mode).objectStore(STORE));
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  }).finally(() => database.close());
}

const toBase64 = (buffer) => btoa(String.fromCharCode(...new Uint8Array(buffer)));

export async function getDevice({ name, token }) {
  if (!window.isSecureContext) {
    throw new Error("open this page on localhost or over HTTPS to sign payments");
  }
  const stored = await withStore("readonly", (store) => store.get(name));
  if (stored) return stored;
  const device = await createDevice(token);
  await withStore("readwrite", (store) => store.put(device, name));
  return device;
}

export async function createDevice(token) {
  const keys = await crypto.subtle.generateKey({ name: "Ed25519" }, false, ["sign", "verify"]);
  const publicKey = toBase64(await crypto.subtle.exportKey("raw", keys.publicKey));
  const { id } = await registerDevice(token, publicKey);
  return { id, privateKey: keys.privateKey };
}

export const forgetDevice = (name) => withStore("readwrite", (store) => store.delete(name));

export async function signIntent(device, intent) {
  const sorted = Object.fromEntries(
    Object.keys(intent)
      .sort()
      .map((key) => [key, intent[key]]),
  );
  const message = new TextEncoder().encode(JSON.stringify(sorted));
  return toBase64(await crypto.subtle.sign({ name: "Ed25519" }, device.privateKey, message));
}
