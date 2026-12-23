/* A theme's short link (the theme builder's Copy a link to it): beta testers found a theme's link, with the whole theme
   in it, too long to share. The theme's link code is locked in this page (AES-GCM, with a new random key) and kept for
   a year on Hoard's share server (share/worker.mjs), as a shared set is. The key goes only in the link, after its "#",
   which a browser never sends anywhere, so what the server keeps can't be read by anyone but whoever has the link.
   This is the theme builder's only request, and only to Hoard's share server. A theme's long link still works, and is
   what's copied when the share server can't be reached. */
(function (root) {
  "use strict";
  const SHARE_SERVER = "https://hoard-share.furryup.link";
  const LOCKED_AS = new TextEncoder().encode("Hoard theme T1");
  const SHORT = /^([0-9A-Za-z]{10})\.([A-Za-z0-9_-]{22})$/;   // a short link's part after "#t=": its id, then its key
  const ASKED = { credentials: "omit", cache: "no-store", referrerPolicy: "no-referrer" };
  // How long a request to the share server may take before it's given up on (then the long link is copied).
  const timed = () => (typeof AbortSignal !== "undefined" && AbortSignal.timeout ? { signal: AbortSignal.timeout(8000) } : {});
  // Bytes as URL-safe base64.
  const b64 = bytes => { let s = ""; for (const b of bytes) s += String.fromCharCode(b); return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); };
  // URL-safe base64 as bytes.
  const unb64 = t => Uint8Array.from(atob(t.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((t.length + 3) % 4)), c => c.charCodeAt(0));

  // A theme's link code, kept locked on the share server: its short link's part after "#t=" (id.key). Throws when the
  // share server can't keep it (unreachable, busy, or too many at once).
  async function make(code) {
    const key = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12));
    const k = await crypto.subtle.importKey("raw", key, "AES-GCM", false, ["encrypt"]);
    const sealed = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv, additionalData: LOCKED_AS }, k, new TextEncoder().encode(code)));
    const data = new Uint8Array(iv.length + sealed.length);
    data.set(iv);
    data.set(sealed, iv.length);
    const r = await fetch(`${SHARE_SERVER}/v1/themes`, { ...ASKED, ...timed(), method: "POST", headers: { "Content-Type": "application/json" },
                                                         body: JSON.stringify({ data: b64(data) }) });
    const got = r.status === 201 ? await r.json() : null;
    if (!got || !/^[0-9A-Za-z]{10}$/.test(got.id)) throw new Error("The share server didn't keep it.");
    return `${got.id}.${b64(key)}`;
  }

  // The theme's link code behind a short link's part after "#t=", or {why} it can't be had.
  async function open(short) {
    const m = SHORT.exec(short || "");
    if (!m) return { why: "That link's address is cut short: copy all of it, and try again." };
    let r, got = null;
    try { r = await fetch(`${SHARE_SERVER}/v1/themes/${m[1]}`, { ...ASKED, ...timed() }); }
    catch (e) { return { why: "Couldn't reach Hoard's share server, where this link's theme is kept. Check your connection, and try again." }; }
    if (r.status === 404) return { why: "This link's theme isn't kept any more: a theme's short link lasts a year. Ask for the theme again." };
    try { if (r.ok) got = await r.json(); } catch (e) { /* (not the server's answer: an error page on the way) */ }
    if (!got || typeof got.data !== "string") return { why: "Hoard's share server is busy. Try again in a while." };
    try {
      const bytes = unb64(got.data), k = await crypto.subtle.importKey("raw", unb64(m[2]), "AES-GCM", false, ["decrypt"]);
      return { code: new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: bytes.subarray(0, 12), additionalData: LOCKED_AS }, k, bytes.subarray(12))) };
    } catch (e) { return { why: "This link's key doesn't open its theme: part of the link is missing or changed. Copy all of it, and try again." }; }
  }

  root.HoardThemeLink = { make, open, SHARE_SERVER };
})(window);
