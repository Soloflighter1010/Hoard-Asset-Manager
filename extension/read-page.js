// What the product page you're on says about the product, read in that tab only when you click Hoard's button (the
// browser's activeTab: no other page, and never in the background). It's run as one function in the page, so it uses
// nothing from outside itself, and returns plain text only: never the page's markup, and nothing about you.
"use strict";

// The store a page is on, the product's name and creator, its public page, a version the page mentions, and
// whether it's a product's own page. Stores change their pages: the guide asks you to check what's read.
function readProductPage() {
  const host = location.hostname.toLowerCase().replace(/\.$/, "");
  // Whether the page is on a site or one of its subdomains.
  const on = site => host === site || host.endsWith("." + site);
  const store = on("booth.pm") ? "booth" : on("gumroad.com") ? "gumroad" : on("payhip.com") ? "payhip"
    : on("itch.io") ? "itch" : on("jinxxy.com") ? "jinxxy" : "";
  const path = location.pathname;
  const isProduct = {
    booth: /\/items\/\d+/.test(path),
    gumroad: /^\/l\/[^/]+/.test(path),
    payhip: /^\/b\/[A-Za-z0-9]+/.test(path),
    itch: host !== "itch.io" && /^\/[^/]+\/?$/.test(path),
    jinxxy: /^\/[^/]+\/[^/]+\/?$/.test(path) && !/^\/(my|market|search|login|signup)\b/.test(path),
  }[store] || false;
  // Plain, short text: no control characters, single spaces.
  const tidy = (s, max = 300) => String(s || "").replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]/g, " ")
    .replace(/\s+/g, " ").trim().slice(0, max);
  // A meta tag's content, by its property or name.
  const meta = n => (document.querySelector(`meta[property="${n}"], meta[name="${n}"]`) || {}).content || "";
  let product = null;   // a schema.org Product the page describes itself with, if it does
  for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
    try {
      const d = JSON.parse(s.textContent);
      for (const x of [].concat(d && d["@graph"] ? d["@graph"] : d)) {
        if (x && /Product/i.test([].concat(x["@type"] || []).join(" "))) product = product || x;
      }
    } catch (e) { /* (not JSON: another script's) */ }
  }
  const title = tidy(meta("og:title") || document.title);
  let name = tidy(product && product.name), creator = "";
  if (product) {
    const by = product.brand || product.author || product.manufacturer;
    creator = tidy(by && (by.name || (typeof by === "string" ? by : "")));
  }
  // The stores' own titles: "Name - Shop - BOOTH", "Name by Creator", "Name | Shop"
  const parts = title.split(/\s+[-|｜]\s+/).filter(Boolean);
  if (store === "booth" && parts.length >= 3 && /^booth$/i.test(parts[parts.length - 1])) {
    name = name || parts.slice(0, -2).join(" - "); creator = creator || parts[parts.length - 2];
  }
  const byWord = title.match(/^(.+?)\s+by\s+(.+?)(?:\s+[-|｜]\s+.*)?$/i);
  if (byWord && (store === "itch" || store === "jinxxy" || store === "gumroad")) { name = name || byWord[1]; creator = creator || byWord[2]; }
  if (store === "itch" && !creator) creator = host.split(".")[0];
  if (store === "payhip" && !creator) creator = tidy(meta("og:site_name"));
  if (store === "gumroad" && !creator && host !== "gumroad.com") creator = host.split(".")[0];
  name = tidy(name || parts[0] || (document.querySelector("h1") || {}).textContent, 300);
  creator = tidy(creator, 200);
  const canonical = (document.querySelector('link[rel="canonical"]') || {}).href || meta("og:url") || location.href;
  let url = "";
  try { const u = new URL(canonical, location.href); url = u.origin + u.pathname.replace(/\/$/, ""); } catch (e) { /* none */ }
  const text = (document.body ? document.body.innerText : "").slice(0, 200000);
  const ver = text.match(/(?:\b[Vv]er(?:sion)?\.?\s*|(?<![0-9A-Za-z.])[vV])(\d{1,4}(?:\.\d{1,4}){1,3})(?![0-9])/);
  return { store, isProduct, url, name, creator, version: ver ? ver[1] : "", title: title.slice(0, 300) };
}
