"use client";

import { useQuery } from "@tanstack/react-query";

import { Badge } from "@/components/ingot/badge";
import { SOURCE_LABEL, type ExternalPrediction } from "@/lib/external-predictions";
import { getExternalPredictions } from "@/lib/external-predictions.client";

const fmt = (value: number | null | undefined) => (value ? value.toFixed(2) : "—");

function SourceRow({ row }: { row: ExternalPrediction }) {
  const p = row.probabilities;
  return (
    <div className="ext-row">
      <div className="ext-source">
        <strong>{SOURCE_LABEL[row.source]}</strong>
        {row.league ? <span title={row.league}>{row.league}</span> : null}
      </div>
      <div className="ext-data">
        {p ? (
          <div className="ext-probs" aria-label="Home, draw and away chances">
            <span>1 <b>{Math.round(p.home)}%</b></span>
            <span>X <b>{Math.round(p.draw)}%</b></span>
            <span>2 <b>{Math.round(p.away)}%</b></span>
          </div>
        ) : (
          <span className="ext-tip">{row.tip ?? "No tip"}</span>
        )}
        {row.score ? <span className="ext-score">{row.score}</span> : null}
        {row.odds ? <span className="ext-odds">{fmt(row.odds.home)} · {fmt(row.odds.draw)} · {fmt(row.odds.away)}</span> : null}
        {row.tipOdds != null ? <span className="ext-odds">@ {row.tipOdds.toFixed(2)}</span> : null}
      </div>
    </div>
  );
}

/** Third-party tips for one fixture. Renders nothing until a cached row matches. */
export function ExternalPredictions({ home, away }: { home: string; away: string }) {
  const q = useQuery({
    queryKey: ["external-predictions", home, away],
    queryFn: () => getExternalPredictions(home, away),
    staleTime: 10 * 60_000,
  });
  const rows = q.data?.rows ?? [];
  if (!rows.length) return null;

  return (
    <section className="mp-card">
      <div className="pred-head">
        <h2>Third-party predictions</h2>
        <Badge variant="outline">{rows.length} scraped {rows.length === 1 ? "source" : "sources"}</Badge>
      </div>
      <div className="ext-list">
        {rows.map((row, i) => <SourceRow key={`${row.source}-${i}`} row={row} />)}
      </div>
      <p className="pred-note">Scraped tips from Forebet, PredictZ and WinDrawWin, shown for comparison. These are not Scoreline model output. Respect each source&apos;s terms before reusing them.</p>
    </section>
  );
}
