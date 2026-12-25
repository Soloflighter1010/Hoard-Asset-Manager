# Hoard's counter

This folder is the server behind **Hoard in numbers** (`site/stats.html` on Hoard's website). A Hoard whose owner
turns on **Share anonymous counts** in Settings (it's off unless they do) sends it one short ping a day, and every
12 hours it makes a snapshot of the totals that the website draws as charts.

It's a [Cloudflare Worker](https://developers.cloudflare.com/workers/) (`worker.mjs`) at
`https://hoard-stats.furryup.link`, with the totals kept in one
[Durable Object](https://developers.cloudflare.com/durable-objects/). Until it's set up, the website's page says the
numbers aren't available, and a Hoard with counts turned on simply gets no answer (it tries again the next day).

## What's counted, and what isn't

A ping is exactly this, and nothing else is accepted:

    {"v": "6.0.0-beta.3", "since": "2026-11", "assets": 120}

- `v`: the version of Hoard.
- `since`: the month it was installed.
- `assets`: how many products it looks after, rounded to the nearest 10.

There's no ID, name, store, product or setting in it, so two days' pings can't be told to come from the same Hoard.
The counter never keeps a ping: it adds one to that day's count of Hoards, adds its assets to that day's total, and
adds one to each of three tallies (that version, that month, that library size) separately. So what's kept can't
say which version went with which month or which size. A ping from a version GitHub shows as one of Hoard's
releases is also added, the same way, to that day's verified totals, which the website shows with **Verified Hoards
only** (that proves the version is real, not that the ping came from a real copy of Hoard). The IP address a ping comes from is never kept: Cloudflare's
rate limiting counts how many pings one address sends a minute, and turns away more than 5. Nothing is logged.

In the snapshot, a version or a month that fewer than 3 Hoards had that day is shown as "Other", and a library size
with fewer than 3 as none, so no one stands out. Days are kept 400 days, then deleted.

## Setting it up

You do this once. It takes about 10 minutes.

### What you need

- The Cloudflare account that has `furryup.link`. The free plan is enough: it includes Durable Objects (with
  SQLite storage), cron triggers and rate limiting.
- [Node.js](https://nodejs.org/), version 20 or newer. To check, run `node --version` in a terminal.
- This repository on your computer: the `stats` folder is all you need from it.

### Step 1: Open a terminal in this folder

    cd path\to\Hoard-Asset-Manager\stats

Every command below is run from here.

### Step 2: Sign in to Cloudflare

    npx wrangler login

If `npx` asks to install Wrangler, type `y` and press Enter. Your browser opens Cloudflare: sign in if it asks, then
choose **Allow**. (If you've already done this for the share server, you're still signed in.)

### Step 3: Make sure the address is free

In the [Cloudflare dashboard](https://dash.cloudflare.com/), open `furryup.link`, then **DNS**, then **Records**.
There mustn't be a record named `hoard-stats`. If there is, delete it. Cloudflare makes the record itself in step 4.

### Step 4: Deploy

    npx wrangler deploy

It uploads the Worker, makes the Durable Object's storage, and sets up the 12-hour schedule. It should end with
something like:

    Deployed hoard-stats triggers
      hoard-stats.furryup.link (custom domain)
      schedule: 5 */12 * * *

If it stops with an error about `ratelimits`, open `wrangler.toml`, delete the four lines from `[[ratelimits]]` to
`simple = { limit = 5, period = 60 }`, save, and run `npx wrangler deploy` again. The Worker works without it.

### Step 5 (optional): A GitHub token for the download counts

Every 12 hours the counter reads Hoard's releases from GitHub's API for their download counts. GitHub limits how
often an address may ask without signing in, and Cloudflare's addresses are shared, so now and then GitHub may say
no. The page then keeps showing the last counts it had. To avoid that, give the counter a token that can only read
public things:

1. On GitHub, open **Settings**, **Developer settings**, **Personal access tokens**, **Fine-grained tokens**, and
   choose **Generate new token**.
2. Name it `hoard-stats`, choose **Public repositories** under **Repository access**, add no permissions, and
   generate it.
3. Run this, and paste the token when it asks:

       npx wrangler secret put GITHUB_TOKEN

The token stays in Cloudflare. Never put it in a file here.

### Step 6: Check it's working

Open this address in your browser:

    https://hoard-stats.furryup.link/v1/stats

Until the first snapshot, you'll see `{"error":"There are no numbers yet: the first are made within 12 hours."}`.
That's the right answer: the counter is up. After the next 00:05 or 12:05 UTC you'll see the snapshot instead. Its
`days` list starts empty and grows once Hoards with counts turned on start sending.

### Step 7: Merge the website's page

Once step 6 works, the website's **Hoard in numbers** page can go live: merge its pull request, and the next site
deploy puts it up.

## Later

- **Changing the Worker:** edit `worker.mjs`, then run `npx wrangler deploy` here again.
- **How much it's used:** in the dashboard, **Workers & Pages**, `hoard-stats`, **Metrics**.
- **Starting over:** the totals are kept in the `Totals` Durable Object. Deleting the Worker in the dashboard deletes
  them with it.

## Limits

On Cloudflare's free plan: 100,000 Worker requests a day, and Durable Objects' free allowance (100,000 requests and
plenty of storage a day). One ping a Hoard a day is far under that. A ping past the limits is turned away, and that
Hoard tries again the next day.

## How it works

| Request | What it does |
|---|---|
| `POST /v1/ping` `{"v", "since", "assets"}` | From Hoard only (a web page's request, which sends its `Origin`, is refused). Adds it to today's totals. Answers 204. |
| `GET /v1/stats` | The latest snapshot (below). Only Hoard's website may read it in a browser. Cached 30 minutes. |

Every 12 hours (`crons` in `wrangler.toml`) the Worker reads GitHub's list of Hoard's releases and has the Durable
Object make a new snapshot:

```json
{
  "schema": 1,
  "updated": "2026-12-23T12:05:00Z",
  "day": "2026-12-22",
  "days": [{"day": "2026-12-22", "hoards": 456, "assets": 99680, "verified": {"hoards": 411, "assets": 89920}}],
  "latest": {
    "day": "2026-12-22", "hoards": 456, "assets": 99680,
    "versions": [["5.3.4", 164], ["6.0.0-beta.3", 123], ["Other", 25]],
    "since": [["2026-11", 61], ["2026-12", 77], ["Other", 5]],
    "sizes": [["0-49", 82], ["50-199", 156], ["200-499", 123], ["500-999", 59], ["1000-2499", 27], ["2500+", 9]],
    "verified": {"hoards": 411, "assets": 89920, "versions": [["5.3.4", 164], ["6.0.0-beta.3", 123]], "since": [], "sizes": []}
  },
  "downloads": {"total": 14873, "releases": [{"version": "6.0.0-beta.3", "downloads": 412, "beta": true, "published": "2026-12-20"}]}
}
```

`days` runs from the first day counted to yesterday (today isn't over), a day without pings as 0. `latest` is
yesterday's split by version, install month and library size. `downloads` counts each release's installers and app
bundles (updates included), newest release first, the newest 12.

A version GitHub hasn't released is counted as "Other", so a made-up version can't show up on the page. When a ping
names a version that isn't on the counter's list, it asks GitHub again (an hour apart at most), so a new release's
pings are verified from the start and made-up versions can't make it ask more often.

## Tests

From the repository's folder: `node --test stats/worker.test.mjs` (`tests/test_stats_page.py` runs them with Hoard's
tests). They use `fake_storage.mjs`, a stand-in for the Durable Object's storage, which isn't deployed.
