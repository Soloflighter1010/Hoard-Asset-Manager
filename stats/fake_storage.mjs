/* A stand-in for a Durable Object's storage (get, put, delete, list) and its namespace, for the counter's tests
   (worker.test.mjs). Values are copied in and out as structured clones, as Cloudflare's are. Not deployed. */
import { Totals } from "./worker.mjs";

export function fakeStorage() {
  const kept = new Map();
  return {
    kept,
    async get(key) { return kept.has(key) ? structuredClone(kept.get(key)) : undefined; },
    async put(key, value) { kept.set(key, structuredClone(value)); },
    async delete(key) { return kept.delete(key); },
    async list({ prefix = "" } = {}) {
      return new Map([...kept.keys()].filter(k => k.startsWith(prefix)).sort().map(k => [k, structuredClone(kept.get(k))]));
    },
  };
}

// The TOTALS binding: one Totals for every name, as the Worker asks for one ("totals")
export function fakeTotals(storage = fakeStorage()) {
  const object = new Totals({ storage }, {});
  object.fetcher = async () => Response.json([]);   // (GitHub, as the tests' stand-in: no releases, never the real one)
  return { storage, object, idFromName: name => name, get: () => ({ fetch: request => object.fetch(request) }) };
}

export function fakeLimit(allowed = Infinity) {
  let used = 0;
  return { async limit() { used += 1; return { success: used <= allowed }; } };
}
