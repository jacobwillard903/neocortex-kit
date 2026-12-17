// The Bitwarden client crypto NeoVault needs, on Node's built-in crypto only.
// Keys are 64 bytes (32 to encrypt, 32 to sign). Encrypted strings use type 2
// (AES-256-CBC with an HMAC-SHA256 check) or type 4 (RSA-OAEP with SHA-1).
import crypto from "node:crypto";

export const b64 = (buf) => Buffer.from(buf).toString("base64");
export const unb64 = (s) => Buffer.from(s, "base64");

export function makeMasterKey(password, email, iterations) {
  return crypto.pbkdf2Sync(Buffer.from(password, "utf8"), Buffer.from(email.trim().toLowerCase(), "utf8"), iterations, 32, "sha256");
}

export function masterPasswordHash(masterKey, password) {
  return b64(crypto.pbkdf2Sync(masterKey, Buffer.from(password, "utf8"), 1, 32, "sha256"));
}

function hkdfExpand(prk, info, length) {
  const out = [];
  let prev = Buffer.alloc(0);
  for (let i = 1; Buffer.concat(out).length < length; i++) {
    prev = crypto.createHmac("sha256", prk).update(Buffer.concat([prev, Buffer.from(info, "utf8"), Buffer.from([i])])).digest();
    out.push(prev);
  }
  return Buffer.concat(out).subarray(0, length);
}

// The master key only ever protects the user key, after it is stretched to 64 bytes.
export function stretch(masterKey) {
  return Buffer.concat([hkdfExpand(masterKey, "enc", 32), hkdfExpand(masterKey, "mac", 32)]);
}

export const randomKey = () => crypto.randomBytes(64);

export function encrypt(data, key) {
  const iv = crypto.randomBytes(16);
  const c = crypto.createCipheriv("aes-256-cbc", key.subarray(0, 32), iv);
  const ct = Buffer.concat([c.update(Buffer.isBuffer(data) ? data : Buffer.from(String(data), "utf8")), c.final()]);
  const mac = crypto.createHmac("sha256", key.subarray(32, 64)).update(Buffer.concat([iv, ct])).digest();
  return `2.${b64(iv)}|${b64(ct)}|${b64(mac)}`;
}

export function decryptBytes(enc, key) {
  if (enc == null) return null;
  const dot = enc.indexOf(".");
  const type = enc.slice(0, dot);
  if (type !== "2") throw new Error(`unsupported encryption type ${type}`);
  const [iv, ct, mac] = enc.slice(dot + 1).split("|").map(unb64);
  const want = crypto.createHmac("sha256", key.subarray(32, 64)).update(Buffer.concat([iv, ct])).digest();
  if (!crypto.timingSafeEqual(want, mac)) throw new Error("wrong key (check failed)");
  const d = crypto.createDecipheriv("aes-256-cbc", key.subarray(0, 32), iv);
  return Buffer.concat([d.update(ct), d.final()]);
}

export const decrypt = (enc, key) => (enc == null ? null : decryptBytes(enc, key).toString("utf8"));

export function makeKeyPair() {
  const { publicKey, privateKey } = crypto.generateKeyPairSync("rsa", { modulusLength: 2048 });
  return {
    publicKey: publicKey.export({ type: "spki", format: "der" }),
    privateKey: privateKey.export({ type: "pkcs8", format: "der" }),
  };
}

export function rsaEncrypt(data, publicKeyDer) {
  const key = crypto.createPublicKey({ key: publicKeyDer, format: "der", type: "spki" });
  return `4.${b64(crypto.publicEncrypt({ key, padding: crypto.constants.RSA_PKCS1_OAEP_PADDING, oaepHash: "sha1" }, data))}`;
}

export function rsaDecrypt(enc, privateKeyDer) {
  const dot = enc.indexOf(".");
  const type = enc.slice(0, dot);
  if (type !== "4" && type !== "3") throw new Error(`unsupported key type ${type}`);
  const key = crypto.createPrivateKey({ key: privateKeyDer, format: "der", type: "pkcs8" });
  return crypto.privateDecrypt({ key, padding: crypto.constants.RSA_PKCS1_OAEP_PADDING, oaepHash: "sha1" }, unb64(enc.slice(dot + 1).split("|")[0]));
}

// A long random password for robot accounts: 32 random bytes, URL-safe.
export const robotPassword = () => crypto.randomBytes(32).toString("base64url");

// A passphrase a person can type on a phone: six common words and a number.
export function passphrase(words) {
  const pick = () => words[crypto.randomInt(words.length)];
  return [pick(), pick(), pick(), pick(), pick(), pick(), String(crypto.randomInt(10, 100))].join("-");
}
