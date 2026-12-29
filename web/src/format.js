const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });

export const money = (paise) => rupees.format(paise / 100);

export const sentence = (text) => text.charAt(0).toUpperCase() + text.slice(1);

export function toPaise(text) {
  if (!/^\d{1,9}(\.\d{1,2})?$/.test(text.trim())) return null;
  const paise = Math.round(Number(text) * 100);
  return paise > 0 ? paise : null;
}
