// A small client for the vault server (Vaultwarden speaks the Bitwarden API).
// All encryption happens here, on this Mac: the server only ever holds locked data.
import crypto from "node:crypto";
import * as C from "./crypto.mjs";

const DEVICE = { type: 8, name: "NeoVault" }; // 8 = a command line client

// The parts of a card item `get --field` hands out, mapped to Bitwarden's names ("exp" is MM/YY).
export const CARD_FIELDS = { number: "number", code: "code", expMonth: "expMonth", expYear: "expYear", cardholder: "cardholderName", brand: "brand" };

async function call(base, method, path, { token, json, form, headers = {}, raw = false } = {}) {
  const h = { ...headers, "Bitwarden-Client-Name": "cli", "Bitwarden-Client-Version": "2026.7.0" };
  let body;
  if (token) h.Authorization = `Bearer ${token}`;
  if (json !== undefined) { h["Content-Type"] = "application/json"; body = JSON.stringify(json); }
  if (form) { h["Content-Type"] = "application/x-www-form-urlencoded"; body = new URLSearchParams(form).toString(); }
  const res = await fetch(base + path, { method, headers: h, body, redirect: "manual" });
  if (raw) return res;
  const text = await res.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  if (!res.ok) {
    const msg = (data && (data.message || data.Message || data.error_description || data.ErrorModel?.Message)) || res.statusText;
    const err = new Error(`vault server said no (${res.status} ${method} ${path.split("?")[0]}): ${msg}`);
    err.status = res.status;
    throw err;
  }
  return data;
}

export async function alive(base) {
  try { return (await fetch(base + "/alive", { signal: AbortSignal.timeout(3000) })).ok; } catch { return false; }
}

// The owner of the server can let one email address sign up (the admin page).
export async function adminInvite(base, adminToken, email) {
  const login = await call(base, "POST", "/admin/", { form: { token: adminToken }, raw: true });
  const cookie = (login.headers.get("set-cookie") || "").split(";")[0];
  if (!cookie.startsWith("VW_ADMIN=")) throw new Error("the admin token was not accepted");
  try {
    await call(base, "POST", "/admin/invite", { json: { email }, headers: { Cookie: cookie } });
  } catch (e) {
    if (!/already exists/i.test(e.message)) throw e;
  }
}

export async function register(base, { email, name, password, iterations = 600000 }) {
  const token = await call(base, "POST", "/identity/accounts/register/send-verification-email", { json: { email, name, receiveMarketingEmails: false } });
  const masterKey = C.makeMasterKey(password, email, iterations);
  const userKey = C.randomKey();
  const pair = C.makeKeyPair();
  await call(base, "POST", "/identity/accounts/register/finish", {
    json: {
      email, name,
      emailVerificationToken: token,
      masterPasswordHash: C.masterPasswordHash(masterKey, password),
      masterPasswordHint: null,
      key: C.encrypt(userKey, C.stretch(masterKey)),
      kdf: 0, kdfIterations: iterations,
      userAsymmetricKeys: { publicKey: C.b64(pair.publicKey), encryptedPrivateKey: C.encrypt(pair.privateKey, userKey) },
    },
  });
}

// A signed-in session: tokens plus the unlocked keys, kept in memory only.
export class Session {
  // A full sign-in with the master password. The server limits these (about
  // ten a minute), so callers reuse a session through open() below.
  static async login(base, email, password) {
    const pre = await call(base, "POST", "/identity/accounts/prelogin", { json: { email } });
    const iterations = pre.kdfIterations ?? pre.KdfIterations;
    if ((pre.kdf ?? pre.Kdf) !== 0) throw new Error("this account uses a password stretch NeoVault does not support yet (only PBKDF2)");
    const masterKey = C.makeMasterKey(password, email, iterations);
    const deviceId = crypto.createHash("sha256").update(`neovault:${email}`).digest("hex").replace(/^(.{8})(.{4})(.{4})(.{4})(.{12}).*/, "$1-$2-$3-$4-$5");
    const tok = await call(base, "POST", "/identity/connect/token", {
      form: {
        grant_type: "password", username: email, password: C.masterPasswordHash(masterKey, password),
        scope: "api offline_access", client_id: "cli",
        deviceType: String(DEVICE.type), deviceIdentifier: deviceId, deviceName: DEVICE.name,
      },
    });
    const s = Session.fromTokens(base, email, masterKey, tok.access_token, tok.Key || tok.key, tok.PrivateKey || tok.privateKey);
    s.saved = { refresh: tok.refresh_token, key: tok.Key || tok.key, privateKey: tok.PrivateKey || tok.privateKey, iterations };
    return s;
  }

  static fromTokens(base, email, masterKey, access, encKey, encPrivate) {
    const s = new Session();
    s.base = base;
    s.email = email;
    s.token = access;
    s.userId = JSON.parse(Buffer.from(access.split(".")[1], "base64url").toString()).sub;
    s.userKey = C.decryptBytes(encKey, C.stretch(masterKey));
    s.privateKey = C.decryptBytes(encPrivate, s.userKey);
    return s;
  }

  // Reuse a saved session (a refresh token and the still-locked keys, kept in
  // the Keychain by the caller); fall back to a full sign-in.
  static async open(base, email, password, cache) {
    const saved = cache.get();
    if (saved?.refresh) {
      try {
        const tok = await call(base, "POST", "/identity/connect/token", { form: { grant_type: "refresh_token", client_id: "cli", refresh_token: saved.refresh } });
        const s = Session.fromTokens(base, email, C.makeMasterKey(password, email, saved.iterations), tok.access_token, saved.key, saved.privateKey);
        if (tok.refresh_token && tok.refresh_token !== saved.refresh) cache.set({ ...saved, refresh: tok.refresh_token });
        return s;
      } catch (e) {
        if (process.env.NEOVAULT_DEBUG) process.stderr.write(`neovault: saved session not reused: ${e.message}\n`);
        if (e.status === 429) throw e;
      }
    }
    const s = await Session.login(base, email, password);
    cache.set(s.saved);
    return s;
  }

  api(method, path, opts = {}) { return call(this.base, method, path, { ...opts, token: this.token }); }

  async sync() {
    const d = await this.api("GET", "/api/sync?excludeDomains=true");
    this.orgKeys = {};
    for (const o of d.profile.organizations || []) {
      if (o.key) this.orgKeys[o.id] = C.rsaDecrypt(o.key, this.privateKey);
    }
    this.data = d;
    return d;
  }

  keyFor(cipher) {
    const base = cipher.organizationId ? this.orgKeys[cipher.organizationId] : this.userKey;
    if (!base) throw new Error("no key for this item (not confirmed in its folder yet)");
    return cipher.key ? C.decryptBytes(cipher.key, base) : base;
  }

  orgs() {
    return (this.data.profile.organizations || []).map((o) => ({ id: o.id, name: o.name, status: o.status, type: o.type }));
  }

  collections() {
    return (this.data.collections || []).map((c) => ({ id: c.id, orgId: c.organizationId, name: C.decrypt(c.name, this.orgKeys[c.organizationId]) }));
  }

  // Item names, sites and usernames only. Secrets stay locked until asked for.
  logins(orgId) {
    const out = [];
    for (const c of this.data.ciphers || []) {
      if (c.deletedDate || (orgId && c.organizationId !== orgId)) continue;
      let key;
      try { key = this.keyFor(c); } catch { continue; }
      const login = c.login || {};
      out.push({
        id: c.id, orgId: c.organizationId, type: c.type, revised: c.revisionDate,
        name: C.decrypt(c.name, key),
        username: login.username ? C.decrypt(login.username, key) : "",
        uris: (login.uris || []).map((u) => C.decrypt(u.uri, key)).filter(Boolean),
        hasPassword: !!login.password, hasTotp: !!login.totp, hasNotes: !!c.notes, hasCard: !!c.card?.number,
        fieldNames: (c.fields || []).map((f) => C.decrypt(f.name, key)),
        _cipher: c,
      });
    }
    return out;
  }

  // Unlock one secret of one item. The caller decides where it may go.
  secret(item, field) {
    const c = item._cipher;
    const key = this.keyFor(c);
    if (field === "password") return C.decrypt(c.login?.password, key);
    if (field === "username") return C.decrypt(c.login?.username, key);
    if (field === "totp") return C.decrypt(c.login?.totp, key);
    if (field === "notes") return C.decrypt(c.notes, key);
    if (c.card && field === "exp") {
      const m = C.decrypt(c.card.expMonth, key), y = C.decrypt(c.card.expYear, key);
      return m && y ? `${m.padStart(2, "0")}/${y.slice(-2)}` : null;
    }
    if (c.card && CARD_FIELDS[field]) return C.decrypt(c.card[CARD_FIELDS[field]], key);
    for (const f of c.fields || []) if (C.decrypt(f.name, key) === field) return C.decrypt(f.value, key);
    return null;
  }

  // Lock one payment card (the Bitwarden card item) with the folder's key.
  sealCard(orgId, card) {
    const key = this.orgKeys[orgId];
    const e = (v) => (v ? C.encrypt(String(v), key) : null);
    return {
      type: 3, organizationId: orgId, encryptedFor: this.userId, key: null, favorite: false, reprompt: 0, folderId: null,
      name: e(card.name),
      notes: e(card.notes),
      fields: (card.fields || []).map((f) => ({ name: e(f.name), value: e(f.value), type: f.hidden ? 1 : 0, linkedId: null })),
      card: {
        cardholderName: e(card.cardholder), brand: e(card.brand), number: e(card.number),
        expMonth: e(card.expMonth), expYear: e(card.expYear), code: e(card.code),
      },
    };
  }

  async addCard(orgId, collectionId, card) {
    return this.api("POST", "/api/ciphers/create", { json: { cipher: this.sealCard(orgId, card), collectionIds: [collectionId] } });
  }

  async createOrg(name, collectionName) {
    const orgKey = C.randomKey();
    const pair = C.makeKeyPair();
    const org = await this.api("POST", "/api/organizations", {
      json: {
        name, billingEmail: this.email, planType: 0,
        key: C.rsaEncrypt(orgKey, await this.publicKey(this.userId)),
        collectionName: C.encrypt(collectionName, orgKey),
        keys: { publicKey: C.b64(pair.publicKey), encryptedPrivateKey: C.encrypt(pair.privateKey, orgKey) },
      },
    });
    return org.id;
  }

  async publicKey(userId) {
    const r = await this.api("GET", `/api/users/${userId}/public-key`);
    return C.unb64(r.publicKey);
  }

  async members(orgId) {
    return (await this.api("GET", `/api/organizations/${orgId}/users?includeCollections=true`)).data;
  }

  async inviteReadOnly(orgId, email, collectionId) {
    await this.api("POST", `/api/organizations/${orgId}/users/invite`, {
      json: { emails: [email], type: 2, groups: [], permissions: {}, collections: [{ id: collectionId, readOnly: true, hidePasswords: false, manage: false }] },
    });
  }

  async confirm(orgId, member) {
    const key = C.rsaEncrypt(this.orgKeys[orgId], await this.publicKey(member.userId));
    await this.api("POST", `/api/organizations/${orgId}/users/${member.id}/confirm`, { json: { key } });
  }

  // Lock one login with the folder's key, ready to send to the server.
  sealLogin(orgId, l) {
    const key = this.orgKeys[orgId];
    const e = (v) => (v ? C.encrypt(v, key) : null);
    return {
      type: 1, organizationId: orgId, encryptedFor: this.userId, key: null, favorite: false, reprompt: 0, folderId: null,
      name: e(l.name || l.host || "login"),
      notes: e(l.notes),
      fields: [],
      login: {
        username: e(l.username), password: e(l.password), totp: e(l.totp),
        uris: l.url ? [{ uri: e(l.url), match: null }] : [],
        passwordRevisionDate: null, fido2Credentials: [],
      },
    };
  }

  async importToOrg(orgId, collectionId, collectionName, logins) {
    for (let i = 0; i < logins.length; i += 200) {
      const chunk = logins.slice(i, i + 200);
      await this.api("POST", `/api/ciphers/import-organization?organizationId=${orgId}`, {
        json: {
          ciphers: chunk.map((l) => this.sealLogin(orgId, l)),
          collections: [{ id: collectionId, name: C.encrypt(collectionName, this.orgKeys[orgId]) }],
          collectionRelationships: chunk.map((_, k) => ({ key: k, value: 0 })),
        },
      });
    }
  }

  async updateLogin(orgId, cipherId, l, collectionIds) {
    const body = { ...this.sealLogin(orgId, l), collectionIds };
    await this.api("PUT", `/api/ciphers/${cipherId}`, { json: body });
  }
}
