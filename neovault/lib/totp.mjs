// Six-digit sign-in codes (TOTP) from a saved secret or an otpauth:// link.
import crypto from "node:crypto";

function base32(s) {
  const alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  const clean = s.toUpperCase().replace(/[\s=-]/g, "");
  let bits = "";
  for (const ch of clean) {
    const v = alpha.indexOf(ch);
    if (v < 0) throw new Error("the saved code secret is not valid");
    bits += v.toString(2).padStart(5, "0");
  }
  const bytes = [];
  for (let i = 0; i + 8 <= bits.length; i += 8) bytes.push(parseInt(bits.slice(i, i + 8), 2));
  return Buffer.from(bytes);
}

export function totp(saved, now = Date.now()) {
  let secret = saved.trim(), digits = 6, period = 30, algo = "sha1";
  if (secret.startsWith("otpauth://")) {
    const u = new URL(secret);
    secret = u.searchParams.get("secret") || "";
    digits = Number(u.searchParams.get("digits") || 6);
    period = Number(u.searchParams.get("period") || 30);
    algo = (u.searchParams.get("algorithm") || "SHA1").toLowerCase();
  }
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(now / 1000 / period)));
  const h = crypto.createHmac(algo, base32(secret)).update(counter).digest();
  const off = h[h.length - 1] & 0xf;
  const n = (h.readUInt32BE(off) & 0x7fffffff) % 10 ** digits;
  return String(n).padStart(digits, "0");
}
