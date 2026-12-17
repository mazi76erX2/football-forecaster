<!-- LOVABLE:BEGIN -->
> [!IMPORTANT]
> This project is connected to [Lovable](https://lovable.dev). Avoid rewriting
> published git history — force pushing, or rebasing/amending/squashing commits
> that are already pushed — as it rewrites history on Lovable's side and the
> user will likely lose their project history.
>
> Commits you push to the connected branch sync back to Lovable and show up in
> the editor, so keep the branch in a working state.
<!-- LOVABLE:END -->

- Football data comes from API-Football via server functions (src/lib/football.*) with an in-memory cache; API key is the server secret API_FOOTBALL_KEY. Why: keeps the key private and protects the 100-requests/day free quota.
- Only football is live; other sport tabs show "coming soon" and must never show static fixtures as real results. Why: no live feed exists for them.
- Betting odds come from API-Football on RapidAPI (secret RAPIDAPI_KEY, separate 100/day quota) via getOdds in src/lib/predictions.functions.ts, cached 30 min. Why: separate key/quota, odds change slowly pre-match.
- ML predictions come from the owner's own backend: GET {PREDICTIONS_API_URL}/predictions?fixtures=1,2,3 returning [{fixtureId, homeWin, draw, awayWin, homeGoals, awayGoals, confidence?, model?}], optional PREDICTIONS_API_KEY bearer. Without it, deterministic preview predictions are shown and always labelled PREVIEW. Why: frontend-only; never present sample predictions as model output.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
