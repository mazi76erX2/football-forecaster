export type MatchResult = { match: unknown; limitedUntil?: number | null | undefined; [k: string]: unknown };

/** Keeps the last good match data this browser saw when the provider is rate-limited. */
export function resolveMatch<T extends MatchResult>(
  store: Map<string, T & { savedAt: number }>, id: string, r: T, now = Date.now(),
): T & { savedAt: number } {
  if (r.match) { const v = { ...r, savedAt: now }; store.set(id, v); return v; }
  const prev = store.get(id);
  if (r.limitedUntil && prev) return { ...prev, limitedUntil: r.limitedUntil };
  return { ...r, savedAt: now };
}
