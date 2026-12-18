import { createServerFn } from "./server-fn";
import { z } from "zod";
import { getOddsLimitedUntil, QuotaError, rapidOdds } from "./football.server";
import { previewPrediction, type BookOdds, type Prediction } from "./predictions";

const modelPrediction = z.object({
  fixtureId: z.coerce.number(),
  homeWin: z.number().min(0).max(1), draw: z.number().min(0).max(1), awayWin: z.number().min(0).max(1),
  homeGoals: z.number().int().min(0), awayGoals: z.number().int().min(0),
  confidence: z.number().min(0).max(1).nullish(), model: z.string().nullish(),
  squadHome: z.number().nullish(), squadAway: z.number().nullish(),
});

/**
 * Predictions for a list of fixtures. When PREDICTIONS_API_URL is set, calls
 *   GET {PREDICTIONS_API_URL}/predictions?fixtures=1,2,3
 * expecting a JSON array of { fixtureId, homeWin, draw, awayWin, homeGoals, awayGoals, confidence?, model? }.
 * Optional PREDICTIONS_API_KEY is sent as a Bearer token. Otherwise returns labelled preview data.
 */
export const getPredictions = createServerFn({ method: "GET" })
  .inputValidator((d: unknown) => z.object({ ids: z.array(z.number().int().positive()).max(200) }).parse(d))
  .handler(async ({ data }) => {
    const url = process.env["PREDICTIONS_API_URL"];
    const preview = () => Object.fromEntries(data.ids.map(id => [id, previewPrediction(id)])) as Record<number, Prediction>;
    if (!url || !data.ids.length) return { predictions: preview(), source: "preview" as const, error: null as string | null };
    try {
      const key = process.env["PREDICTIONS_API_KEY"];
      const res = await fetch(`${url.replace(/\/$/, "")}/predictions?fixtures=${data.ids.join(",")}`, { headers: key ? { Authorization: `Bearer ${key}` } : {} });
      if (!res.ok) throw new Error(`status ${res.status}`);
      const list = z.array(modelPrediction).parse(await res.json());
      const modelRows = Object.fromEntries(list.map(p => [p.fixtureId, { ...p, source: "model" }])) as Record<number, Prediction>;
      // Matches outside the model's coverage keep their labelled preview numbers.
      return { predictions: { ...preview(), ...modelRows }, source: "model" as const, error: null };
    } catch (e) {
      console.error("Predictions backend error:", e);
      return { predictions: {} as Record<number, Prediction>, source: "model" as const, error: "Predictions are temporarily unavailable." };
    }
  });

const num = (v: unknown) => { const n = parseFloat(String(v)); return Number.isFinite(n) ? n : null; };

export const getOdds = createServerFn({ method: "GET" })
  .inputValidator((d: unknown) => z.object({ id: z.coerce.number().int().positive() }).parse(d))
  .handler(async ({ data }) => {
    try {
      const [r] = await rapidOdds<any[]>("/odds", { fixture: data.id }, 30 * 60_000);
      const books: BookOdds[] = (r?.bookmakers ?? []).map((b: any) => {
        const bet = (name: string) => (b.bets as any[]).find(x => x.name === name)?.values as { value: string; odd: string }[] | undefined;
        const val = (name: string, v: string) => num(bet(name)?.find(x => x.value === v)?.odd);
        return { bookmaker: b.name, home: val("Match Winner", "Home"), draw: val("Match Winner", "Draw"), away: val("Match Winner", "Away"), over25: val("Goals Over/Under", "Over 2.5"), under25: val("Goals Over/Under", "Under 2.5"), bttsYes: val("Both Teams Score", "Yes"), bttsNo: val("Both Teams Score", "No") };
      });
      return { books, updatedAt: (r?.update as string | undefined) ?? null, error: null as string | null, limitedUntil: getOddsLimitedUntil() };
    } catch (e) {
      return { books: [] as BookOdds[], updatedAt: null, error: e instanceof QuotaError ? "Daily odds limit reached." : e instanceof Error ? e.message : "Odds unavailable", limitedUntil: e instanceof QuotaError ? e.resumesAt : getOddsLimitedUntil() };
    }
  });
