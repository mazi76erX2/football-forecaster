# Prediction sources research

Goal: see what Forebet, PredictZ and WinDrawWin expose, and how (or whether) their
predictions could feed Scoreline. This folder is research only; nothing here runs
in the app.

## Access findings (checked 2026-12-18)

All three sites sit behind Cloudflare. A plain `curl`/`fetch` gets **403 "Just a
moment…"**, so a normal server-side scraper will not work. A real Chrome window
does work: `collect.py` uses Playwright with `channel="chrome"`, headed, and its
own persistent profile (the same pattern as `~/Documents/linkedin-feed-watcher`).
If Cloudflare asks for a human check, it has to be finished in that window.

`robots.txt` (not the same thing as terms of service):

| Site | robots.txt |
|---|---|
| forebet.com | empty response |
| predictz.com | default prediction views allowed; some paths disallowed |
| windrawwin.com | default views allowed; some paths disallowed |

Check each site's terms before doing anything beyond personal research, keep the
request rate low, and never republish their tips as your own.

## What each source gives us (live pages, 2026-12-18)

| | Forebet | PredictZ | WinDrawWin |
|---|---|---|---|
| Page used | `/en/football-predictions` | `/predictions/` | `/tips/england-premier-league/` |
| Rows parsed | 132 | 68 | 7 |
| 1X2 probabilities | **yes** (`57/21/22`) | no | no |
| Predicted score | **yes** (`1-0`) | **yes** (`Home 2-1`) | no |
| 1X2 odds | **yes** (decimal) | **yes** (decimal) | no |
| Own tip / suggested bet | tip (`1`) | outcome + score | **yes** ("Both Teams To Score - Yes") + odds |
| League | yes | yes | from URL |
| Kick-off | yes | no | no |
| Match link | yes | no | yes |

Summary:

- **Forebet is the best fit.** It is the only one with probabilities, a predicted
  score, average goals and odds in one row, which maps almost 1:1 to our
  `Prediction` type.
- **PredictZ** gives a tip (outcome + score) plus 1X2 odds. You can derive implied
  probabilities from the odds, but they include the bookmaker margin.
- **WinDrawWin** league pages give a suggested bet and its price, not a 1X2 model.
  Treat it as a betting signal, not a prediction. Their homepage is mostly odds
  tables; the league pages are the reliable list.

## Normalized shape

`parse.ts` emits:

```ts
type ResearchPrediction = {
  source: "forebet" | "predictz" | "windrawwin";
  league: string | null;
  kickoff: string | null;
  home: string;
  away: string;
  outcome: "home" | "draw" | "away" | null;
  score: string | null;
  probabilities: { home: number; draw: number; away: number } | null; // percent
  odds: { home: number | null; draw: number | null; away: number | null } | null;
  tipOdds: number | null;
  tip: string | null;
  url: string | null;
};
```

Mapping into the app's `Prediction` (`src/lib/predictions.ts`):

| App field | Forebet | PredictZ | WinDrawWin |
|---|---|---|---|
| `homeWin/draw/awayWin` | percentages / 100 | implied from odds | — |
| `homeGoals/awayGoals` | predicted score | tip score | — |
| `confidence` | — | — | — |
| `source` | add `"external"` + provider name | same | same |

## Integration options

1. **Scheduled collector + cache (recommended for research).** Run `collect.py`
   on a machine with Chrome a few times a day, parse, and store the normalized
   rows. The app reads the cache; it never scrapes on a request. This keeps the
   quota/latency/Cloudflare problem out of the request path.
2. **Serverless (Vercel) alone will not work.** Cloudflare blocks plain fetch, and
   a headless browser in a function is fragile. You would need a browser-capable
   worker (local daemon, Vercel Sandbox, or a machine that stays on).
3. **Attribution and labeling.** If any of this is shown, add a provider tag and
   keep our model output visually distinct. Never present an external tip as a
   scoreline model prediction.
4. **Long-term.** Ask the sites for a feed/partnership, or use a licensed odds or
   predictions provider. Scraping is a research bridge, not a product foundation.

## Running it

Collect (needs Python, Playwright and Google Chrome installed):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install playwright
python research/prediction-sources/collect.py
```

On this machine the existing `~/Documents/linkedin-feed-watcher/.venv` already has
Playwright, so that interpreter can run it directly. Chrome opens in a visible
window; the profile lives in `~/.cache/scoreline-research/chrome-profile` by
default (never commit it).

Parse the saved pages with Bun:

```bash
bun research/prediction-sources/parse.ts pages/*.html --out data/external-predictions.json
```

That cache file is what the site reads: the match page calls
`/api/external-predictions?home=…&away=…`, which matches rows by team name and
renders the `External predictions` card. `pages/` and the cache are gitignored.
`sample-output.json` shows two rows per source.

On Vercel the JSON file cache is ephemeral; for production, write the parsed rows
to Blob/Postgres (or KV) and point `EXTERNAL_PREDICTIONS_FILE`/the loader at it.

The selectors are from the live DOM of 2026-12-18. These sites change markup
often, so expect to fix selectors; that fragility is itself part of the
integration decision.
