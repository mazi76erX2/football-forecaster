"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { LimitBanner } from "@/components/LimitBanner";
import { Button } from "@/components/ui/button";
import { getOdds, getPredictions } from "@/lib/predictions.client";
import { bestOdds, pct, valuePicks, type Outcome, type Prediction } from "@/lib/predictions";

export const predictionsQuery = (ids: number[]) => ({
  queryKey: ["predictions", ids.join(",")],
  queryFn: () => getPredictions({ data: { ids } }),
  staleTime: 10 * 60_000,
  enabled: ids.length > 0,
});

const oddsQuery = (id: number) => ({ queryKey: ["odds", id], queryFn: () => getOdds({ data: { id } }), staleTime: 30 * 60_000 });

export const SourceTag = ({ p }: { p: Prediction }) =>
  p.source === "preview" ? <span className="pred-tag" title="Sample prediction until the prediction model is connected">PREVIEW · NOT A MODEL</span> : <span className="pred-tag model" title="This is Scoreline's own model output">{p.model ? `OUR MODEL · ${p.model}` : "OUR MODEL"}</span>;

/** One bar for every prediction in the app: our model, Forebet, PredictZ, WinDrawWin. */
export function ProbabilityBar({ home, draw, away, label }: { home: number; draw: number; away: number; label?: string }) {
  const total = home + draw + away || 1;
  const [h, d, a] = [home, draw, away].map((v) => Math.round((v / total) * 100));
  return (
    <div className="pred-bar" role="img" aria-label={label ?? `Home ${h}%, draw ${d}%, away ${a}%`}>
      <i style={{ flex: home }} />
      <i style={{ flex: draw }} />
      <i style={{ flex: away }} />
    </div>
  );
}

type ModelInfo = {
  trainedAt: string;
  rows: Record<string, number>;
  test: Record<string, { log_loss: number; brier: number; accuracy: number } | null>;
};

function PredictionDetails({ p }: { p: Prediction }) {
  const info = useQuery({
    queryKey: ["model-info"],
    staleTime: Infinity,
    queryFn: async (): Promise<ModelInfo | null> => {
      const res = await fetch("/api/model-info");
      return res.ok ? ((await res.json()) as ModelInfo) : null;
    },
  });
  const blend = info.data?.test["blend_50_50"];
  const market = info.data?.test["market_baseline"];

  return (
    <div className="pred-details" id="pred-details">
      <dl>
        <div><dt>Model</dt><dd>{p.model ?? "preview generator"}</dd></div>
        <div><dt>Predicted score</dt><dd>{p.homeGoals} : {p.awayGoals}</dd></div>
        <div><dt>Confidence</dt><dd>{p.confidence != null ? pct(p.confidence) : "not published"}</dd></div>
        <div><dt>1 · X · 2</dt><dd>{pct(p.homeWin)} · {pct(p.draw)} · {pct(p.awayWin)}</dd></div>
        {p.squadHome != null || p.squadAway != null ? <div><dt>Squad rating (FC27)</dt><dd>{p.squadHome?.toFixed(1) ?? "—"} vs {p.squadAway?.toFixed(1) ?? "—"}</dd></div> : null}
      </dl>
      {p.source === "model" ? (
        <p>Two heads - a gradient-boosted 1X2 classifier and a Poisson goal model - are blended 50/50. Inputs are as-of-kickoff Elo, form, rest days and market odds, trained on EPL + PSL results with a time-based split.</p>
      ) : (
        <p>Preview numbers are deterministic samples so the layout can be designed before the model is connected. They are not model output.</p>
      )}
      {blend ? (
        <p className="pred-details-metrics">
          Held-out test: log loss {blend.log_loss} · Brier {blend.brier} · accuracy {pct(blend.accuracy)}
          {market ? ` · closing odds ${market.log_loss} log loss` : ""}.
        </p>
      ) : null}
      <p className="pred-details-sources">Sources: football-data.co.uk (EPL), engsoccerdata + RSSSF (PSL), API-Football (fixtures and odds). EA FC 27 squad ratings are shown as context only; they are not model inputs.</p>
    </div>
  );
}

/** Compact 1 / X / 2 chips for a match row. */
export function RowPrediction({ p }: { p?: Prediction | undefined }) {
  if (!p) return null;
  const top = Math.max(p.homeWin, p.draw, p.awayWin);
  return <span className="row-pred" title={p.source === "preview" ? "Preview prediction (sample)" : "Model prediction"}>
    <span className={p.homeWin === top ? "top" : ""}>1 {pct(p.homeWin)}</span>
    <span className={p.draw === top ? "top" : ""}>X {pct(p.draw)}</span>
    <span className={p.awayWin === top ? "top" : ""}>2 {pct(p.awayWin)}</span>
  </span>;
}

export function PredictionCard({ fixtureId, home, away, withOdds = false }: { fixtureId: number; home: string; away: string; withOdds?: boolean }) {
  const [open, setOpen] = useState(false);
  const q = useQuery(predictionsQuery([fixtureId]));
  const o = useQuery({ ...oddsQuery(fixtureId), enabled: withOdds });
  const p = q.data?.predictions[fixtureId];
  if (q.isLoading) return <div className="mp-card mp-empty">Loading prediction…</div>;
  if (!p) return <div className="mp-card mp-empty">{q.data?.error ?? "No prediction for this match yet."}</div>;
  const picks = withOdds && o.data?.books.length ? valuePicks(p, o.data.books) : [];
  const name: Record<Outcome, string> = { home: `${home} win`, draw: "Draw", away: `${away} win` };
  return (
    <section className="mp-card">
      <div className="pred-head">
        <h2>Scoreline model prediction</h2>
        <div className="pred-head-actions">
          <SourceTag p={p} />
          <Button variant="ghost" size="sm" className="pred-details-toggle" aria-expanded={open} aria-controls="pred-details" onClick={() => setOpen((v) => !v)}>{open ? "Hide details" : "Details"}</Button>
        </div>
      </div>
      <div className="pred-score"><span>{home}</span><div><small>PREDICTED SCORE</small><strong>{p.homeGoals} : {p.awayGoals}</strong></div><span>{away}</span></div>
      <ProbabilityBar home={p.homeWin} draw={p.draw} away={p.awayWin} label="Scoreline model: home, draw and away chances" />
      <div className="pred-legend"><span><b>{pct(p.homeWin)}</b>{home}</span><span><b>{pct(p.draw)}</b>Draw</span><span><b>{pct(p.awayWin)}</b>{away}</span></div>
      {open ? <PredictionDetails p={p} /> : null}
      {withOdds && o.data?.books.length ? <>
        <h2 style={{ marginTop: 22 }}>Value picks</h2>
        {picks.length ? <div className="value-list">{picks.map(v => <div className="value-pick" key={v.outcome}><span><strong>{name[v.outcome]}</strong> · {v.bookmaker} @ {v.odds.toFixed(2)}</span><span>Model {pct(v.modelProb)} vs odds {pct(v.impliedProb)} · <b>+{pct(v.edge)} edge</b></span></div>)}</div> : <p className="pred-note">No outcome where the prediction beats the best available odds by 5% or more.</p>}
      </> : null}
      <p className="pred-note">{p.source === "preview" ? "Preview only: sample numbers, not a real model prediction. Real predictions appear once your prediction service is connected." : `Model prediction${p.confidence != null ? ` · confidence ${pct(p.confidence)}` : ""}.`} Not betting advice.</p>
    </section>
  );
}

export function OddsCard({ fixtureId, home, away }: { fixtureId: number; home: string; away: string }) {
  const q = useQuery(oddsQuery(fixtureId));
  if (q.isLoading) return <div className="mp-card mp-empty">Loading odds…</div>;
  if (q.data?.limitedUntil && !q.data.books.length) return <LimitBanner resumesAt={q.data.limitedUntil} />;
  const books = q.data?.books ?? [];
  if (!books.length) return <div className="mp-card mp-empty">{q.data?.error ?? "Bookmakers haven't published odds for this match. Odds usually appear a few days before kick-off and are removed after the match."}</div>;
  const best = { home: bestOdds(books, "home")?.odds, draw: bestOdds(books, "draw")?.odds, away: bestOdds(books, "away")?.odds };
  const f = (v: number | null) => (v ? v.toFixed(2) : "—");
  return (
    <section className="mp-card" style={{ overflowX: "auto" }}>
      <h2>Odds comparison · {books.length} bookmakers</h2>
      <table className="mp-table odds-table">
        <thead><tr><th>Bookmaker</th><th className="num" title={home}>1</th><th className="num">X</th><th className="num" title={away}>2</th><th className="num">O 2.5</th><th className="num">U 2.5</th><th className="num">BTTS</th></tr></thead>
        <tbody>{books.map(b => <tr key={b.bookmaker}><td>{b.bookmaker}</td><td className={`num ${b.home && b.home === best.home ? "best" : ""}`}>{f(b.home)}</td><td className={`num ${b.draw && b.draw === best.draw ? "best" : ""}`}>{f(b.draw)}</td><td className={`num ${b.away && b.away === best.away ? "best" : ""}`}>{f(b.away)}</td><td className="num">{f(b.over25)}</td><td className="num">{f(b.under25)}</td><td className="num">{f(b.bttsYes)}</td></tr>)}</tbody>
      </table>
      <p className="pred-note">Best price for each result highlighted. Odds from API-Football{q.data?.updatedAt ? ` · updated ${new Date(q.data.updatedAt).toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}` : ""}.</p>
    </section>
  );
}
