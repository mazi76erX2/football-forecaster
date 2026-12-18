// Client-safe prediction + odds types and helpers.
// Predictions come from the owner's own ML backend (PREDICTIONS_API_URL). Until it is
// connected, deterministic PREVIEW predictions are shown and always labelled as such.

export type Prediction = {
  fixtureId: number;
  homeWin: number; // probability 0..1
  draw: number;
  awayWin: number;
  homeGoals: number; // predicted score
  awayGoals: number;
  confidence?: number | null; // 0..1
  model?: string | null;
  squadHome?: number | null; // current EA FC squad rating, context only
  squadAway?: number | null;
  source: "model" | "preview";
};

export type BookOdds = { bookmaker: string; home: number | null; draw: number | null; away: number | null; over25: number | null; under25: number | null; bttsYes: number | null; bttsNo: number | null };

export type Outcome = "home" | "draw" | "away";
export type ValuePick = { outcome: Outcome; bookmaker: string; odds: number; modelProb: number; impliedProb: number; edge: number };

const hash = (n: number, salt: number) => {
  let x = (n * 2654435761 + salt * 40503) >>> 0;
  x ^= x >>> 16; x = Math.imul(x, 73244475) >>> 0; x = (x ^ (x >>> 16)) >>> 0;
  return (x % 10000) / 10000;
};

/** Stand-in prediction used until the real model is connected. Never presented as a model output. */
export function previewPrediction(fixtureId: number): Prediction {
  const h = 0.25 + hash(fixtureId, 1) * 0.4;
  const d = 0.18 + hash(fixtureId, 2) * 0.14;
  const a = Math.max(0.08, 1 - h - d);
  const t = h + d + a;
  const homeWin = h / t, draw = d / t, awayWin = a / t;
  const base = Math.round(hash(fixtureId, 3) * 2);
  const homeGoals = homeWin > awayWin + 0.08 ? base + 1 : base;
  const awayGoals = awayWin > homeWin + 0.08 ? base + 1 : draw >= Math.max(homeWin, awayWin) ? homeGoals : base;
  return { fixtureId, homeWin, draw, awayWin, homeGoals, awayGoals, confidence: 0.5 + hash(fixtureId, 4) * 0.3, model: null, source: "preview" };
}

export const bestOdds = (books: BookOdds[], o: Outcome) =>
  books.reduce<{ bookmaker: string; odds: number } | null>((best, b) => { const v = b[o]; return v && (!best || v > best.odds) ? { bookmaker: b.bookmaker, odds: v } : best; }, null);

/** Picks where the model's probability beats the best available price by at least `minEdge`. */
export function valuePicks(p: Prediction, books: BookOdds[], minEdge = 0.05): ValuePick[] {
  const probs: Record<Outcome, number> = { home: p.homeWin, draw: p.draw, away: p.awayWin };
  return (["home", "draw", "away"] as Outcome[]).flatMap(o => {
    const best = bestOdds(books, o);
    if (!best) return [];
    const edge = probs[o] * best.odds - 1;
    return edge >= minEdge ? [{ outcome: o, bookmaker: best.bookmaker, odds: best.odds, modelProb: probs[o], impliedProb: 1 / best.odds, edge }] : [];
  }).sort((a, b) => b.edge - a.edge);
}

export const pct = (v: number) => `${Math.round(v * 100)}%`;
