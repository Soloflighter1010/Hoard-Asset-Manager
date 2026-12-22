# Hoard's signed capability policy

A store's rules can change after a release ships, and a copy of Hoard can only obey a restriction it already knows
how to obey. So official builds read a small, signed policy from Hoard's own website that can switch store
operations off, store by store, until a new release changes the code itself.

It's a **capability policy, not a kill switch.** It can only take store operations away, never switch on anything a
build doesn't do. Your library, downloads, Local, sets, projects and Hoard for Unity keep working whatever it says,
online or not.

Code: [hoard/capability_policy.py](../hoard/capability_policy.py) (fetching, checking, obeying),
[hoard/stores/policy.py](../hoard/stores/policy.py) (the one check every store operation passes),
[hoard/ed25519.py](../hoard/ed25519.py) (signatures, RFC 8032) and
[scripts/capability_policy.py](../scripts/capability_policy.py) (the maintainer's tool). Its shape:
[schemas/capability-policy-v1.schema.json](schemas/capability-policy-v1.schema.json).

## The policy

Published at `https://hoard.furryup.link/api/policy.json`:

```json
{
  "schema_version": 1,
  "policy_revision": 2,
  "issued_at": "2026-12-02T18:00:00Z",
  "expires_at": "2026-12-05T18:00:00Z",
  "minimum_online_version": "5.2.1",
  "stores": {
    "jinxxy": {
      "authentication": false, "inventory_sync": false, "downloads": false,
      "metadata_fetch": false, "wishlist_sync": false, "manual_management": true,
      "reason": "MARKETPLACE_POLICY"
    }
  }
}
```

- `policy_revision` goes up by one with each new policy.
- `issued_at` and `expires_at` are UTC. A policy is valid for at most 7 days.
- `minimum_online_version`: an older Hoard reaches no store at all, and says to update.
- `stores`: for a store, each capability that's `false` is switched off. One that's missing or `true` changes
  nothing.
  - `authentication`: signing in.
  - `inventory_sync`: reading what you own, including Refresh, Quick refresh and the routine check.
  - `downloads`: downloading, checking for updates and listing a product's files.
  - `metadata_fetch`: reading a product's public page or its picture.
  - `wishlist_sync`: reading wishlists.
  - `manual_management`: what you do with what you already have. It's never off.
- `reason` picks what Hoard says. `MARKETPLACE_POLICY` says the store doesn't allow apps to do this.
  `TEMPORARY` says it's paused for now. Anything else gets a general sentence.

## The signature

`policy.json.sig`, beside it, is a detached Ed25519 signature over the policy's **exact bytes**:

```json
{"key_id": "<the first 16 hex digits of the public key's SHA-256>", "signature": "<base64 of 64 bytes>"}
```

Official builds embed the public keys they trust (`TRUSTED_KEYS` in `hoard/capability_policy.py`). The signing key
never goes near the website or this repository.

## What a build checks

A policy is used only when all of these hold:

1. It's signed by a key the build trusts, over exactly the bytes fetched.
2. Its shape is the schema's, with no member given twice.
3. It's valid now: issued no more than 10 minutes in the future (clock skew), and not expired.
4. It says it's valid for no more than 7 days.
5. It's no older than the newest one this copy has seen. The same revision must also have the same bytes. This
   stops an old policy being replayed to undo a newer one.

One that fails is ignored. The one already in force stays until it expires.

## How it's obeyed

- **Which builds:** only builds that trust a key. Builds from source have none until the maintainer adds the
  official key, so they neither fetch a policy nor obey one, and `stores/policy.py`'s compiled rules are all there
  is.
- **When it's fetched:** as Hoard starts, every 6 hours while it runs, and before a store task if the last fetch
  was longer ago than that, from the app or the command line (`hoard login`, `refresh` and `sync`). Between fetches,
  the last valid policy stays in force until it expires, and one that can't be saved (a full disk) stays in force
  until Hoard closes.
- **When the website doesn't answer:** a store task doesn't wait on it again for 15 minutes; the policy in force
  stays. Where the only way out is a proxy, it's fetched through this computer's proxy, from the same https
  address, never redirected: it's trusted for its signature alone.
- **With no valid policy:** none ever fetched, or the last one expired. Hoard then does no store task and says
  why. Everything local works as ever.
- **A task of several steps** (a Sync reads the library, then downloads; the routine check reads it, then checks
  for updates) starts while any of its steps is allowed, and leaves out a step that isn't, saying why, without
  calling the task a failure. A read the policy doesn't allow opens no browser for the store.
- **One guard for everything:** every store operation passes `stores/policy.why_not(store, capability)`: the
  adapters (sign-in, reading, wishlists, downloads, checks), the tasks (in their own thread, as they start, so
  queued and scheduled ones too), product pages and store pictures (a download's too, and a store's own sites you
  added, such as a Payhip shop's). The compiled rules come first: a store this
  build doesn't reach stays out of reach, whatever a policy says.
- **The longest a restriction takes to arrive** is 6 hours for a copy that can reach the website. A copy that can't
  keeps its last policy for at most 7 days, then reaches no store.

## What it never does

- It sends nothing about you. The request is a plain HTTPS GET of two public files on hoard.furryup.link, with no
  account, ID, query or cookie.
- It deletes, locks and uninstalls nothing, and doesn't stop Hoard from opening.
- It doesn't check for updates or install anything. Hoard's update check is a separate thing.
- It doesn't claim to be tamper-proof. Hoard is MIT-licensed, so anyone can build a copy without it. It governs
  official, unmodified builds, so that those follow each store's rules.

## The maintainer's steps

1. **Make a key once, on your own computer:**
   `python3 scripts/capability_policy.py keygen --out ~/hoard-policy.key`. It prints the line to add to
   `TRUSTED_KEYS`. Keep the key file private and backed up.
2. **Write a policy:**
   `python3 scripts/capability_policy.py template --revision 2 --days 3 --off jinxxy=all:MARKETPLACE_POLICY > site/api/policy.json`.
3. **Sign it:** `python3 scripts/capability_policy.py sign site/api/policy.json --key ~/hoard-policy.key`. This
   checks it as Hoard will, then writes `policy.json.sig`.
4. **Publish both files with the website, before the current policy expires.** A policy needs renewing at least
   every 7 days, by a run of steps 2 and 3, or Hoard stops reaching stores.
5. **To replace a key:** add the new one to `TRUSTED_KEYS` beside the old one and release. Then sign with the new
   key, and drop the old one in a later release.
