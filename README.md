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

Without the football keys the UI still runs and shows its unavailable/empty states.
Without `PREDICTIONS_API_URL` the app shows deterministic **PREVIEW** predictions,
always labelled as such.

## Structure

```
src/app/                 Next.js pages, layout and route handlers
src/app/api/             Server endpoints for fixtures, match, standings, h2h, predictions, odds
src/components/          Scoreline components + shadcn/ui primitives
src/lib/                 Football provider clients, server functions, shared types
```

`src/lib/football.server.ts` is the only place that talks to the live providers.
It holds the in-memory caches and quota/rate-limit guards; browser code never sees
the API keys.
