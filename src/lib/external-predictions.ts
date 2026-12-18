// Shared types and team-name matching for third-party predictions
// (Forebet, PredictZ, WinDrawWin). Client-safe: no provider access here.
export type ExternalSource = "forebet" | "predictz" | "windrawwin";

export type ExternalPrediction = {
  source: ExternalSource;
  league: string | null;
  kickoff: string | null;
  home: string;
  away: string;
  outcome: "home" | "draw" | "away" | null;
  score: string | null;
  probabilities: { home: number; draw: number; away: number } | null;
  odds: { home: number | null; draw: number | null; away: number | null } | null;
  tipOdds: number | null;
  tip: string | null;
  url: string | null;
};

export const SOURCE_LABEL: Record<ExternalSource, string> = {
  forebet: "Forebet",
  predictz: "PredictZ",
  windrawwin: "WinDrawWin",
};

const DROP = new Set(["fc", "afc", "cf", "sc", "ac", "club", "the", "de", "cd", "ca", "if", "fk", "bk", "sv", "vfl", "vfb"]);

// Common short forms used by prediction sites.
const ALIASES: Record<string, string> = {
  utd: "united",
  man: "manchester",
  sheff: "sheffield",
  spurs: "tottenham",
  wolves: "wolverhampton",
  wba: "west brom",
  brighton: "brighton",
  inter: "internazionale",
  psg: "paris saint germain",
  ath: "athletic",
  atl: "atletico",
};

export function teamTokens(name: string): string[] {
  return name
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/&/g, " and ")
    .replace(/[^a-z0-9 ]/g, " ")
    .split(/\s+/)
    .flatMap((token) => (ALIASES[token] ?? token).split(" "))
    .filter((token) => token && !DROP.has(token));
}

/** Fuzzy but conservative: same teams, or one name contained in the other, or strong token overlap. */
export function teamMatch(a: string, b: string): boolean {
  const ta = teamTokens(a);
  const tb = teamTokens(b);
  if (!ta.length || !tb.length) return false;
  const sa = ta.join(" ");
  const sb = tb.join(" ");
  if (sa === sb) return true;
  if ((sa.includes(sb) || sb.includes(sa)) && Math.min(sa.length, sb.length) >= 4) return true;
  const shared = ta.filter((token) => tb.includes(token)).length;
  return shared >= 2 && shared / Math.max(ta.length, tb.length) >= 0.5;
}

export function sameFixture(row: Pick<ExternalPrediction, "home" | "away">, home: string, away: string): boolean {
  return teamMatch(row.home, home) && teamMatch(row.away, away);
}
