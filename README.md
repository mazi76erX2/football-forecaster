# Scoreline

Football scores, fixtures, predictions and bookmaker odds in one matchday dashboard.

## Stack

- **Next.js 16** (App Router) with React 19 and TypeScript
- **Bun** for installs and scripts
- **Tailwind CSS v4** + shadcn/ui components
- **TanStack Query** for client-side caching and refetching

## Development

You need [Bun](https://bun.sh) installed.

```sh
bun install
bun run dev
```

Open http://localhost:3000.

Other scripts:

```sh
bun run build    # production build
bun run start    # serve the production build
bun run test     # vitest
bun run lint     # eslint
```

## Environment

Create a `.env.local` for local secrets:

| Variable | Purpose |
|---|---|
| `API_FOOTBALL_KEY` | Live scores, fixtures, line-ups, tables and head-to-head (API-Football) |
| `RAPIDAPI_KEY` | Bookmaker odds (API-Football via RapidAPI) |
| `PREDICTIONS_API_URL` | Your ML prediction service, e.g. `https://predict.example.com` |
| `PREDICTIONS_API_KEY` | Optional bearer token for the prediction service |

Where to get them:

- **Football data** — key and docs: [dashboard.api-football.com](https://dashboard.api-football.com/) · [API-Football documentation](https://www.api-football.com/documentation-v3)
- **Odds** — [API-Football on RapidAPI](https://rapidapi.com/api-sports/api/api-football) (free Basic plan; key is the `X-RapidAPI-Key`) · [RapidAPI dashboard](https://rapidapi.com/developer/dashboard)
- **Predictions** — your own ML service; there is no public URL to sign up for. Point it at a local or deployed backend that serves `GET /predictions?fixtures=1,2,3`.

Without the football keys the UI still runs and shows its unavailable/empty states.
Without `PREDICTIONS_API_URL` the app shows deterministic **PREVIEW** predictions,
always labelled as such.

## Structure

```
src/app/                 Next.js pages, layout and route handlers
src/app/api/             Server endpoints for fixtures, match, standings, h2h, predictions, odds, external tips
src/components/          Scoreline components + shadcn/ui primitives
src/lib/                 Football provider clients, server functions, shared types
research/                Research-only tools (prediction-source scraper)
ml/                      Python ML pipeline for EPL + PSL (training and serving)
```

Optional: `data/external-predictions.json` holds cached third-party tips
(Forebet, PredictZ, WinDrawWin) for the match page's external prediction card.
Generate it with the workflow in `research/prediction-sources/README.md`.

`src/lib/football.server.ts` is the only place that talks to the live providers.
It holds the in-memory and on-disk caches plus the quota/rate-limit guards; browser
code never sees the API keys. When the API-Football daily quota is exhausted,
EPL/PSL fixtures fall back to ESPN's public scoreboard (`src/lib/espn.server.ts`)
and the UI labels them as a fallback.
