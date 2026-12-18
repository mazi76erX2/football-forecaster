"use client";

import { useQuery } from "@tanstack/react-query";

import { Badge } from "@/components/ingot/badge";
import { ProbabilityBar } from "@/components/Predictions";
import { SOURCE_LABEL, type ExternalPrediction } from "@/lib/external-predictions";
import { getExternalPredictions } from "@/lib/external-predictions.client";
import { pct } from "@/lib/predictions";

const fmt = (value: number | null | undefined) => (value ? value.toFixed(2) : "—");

/** Published percentages, or probabilities implied by the 1X2 odds. */
function normalized(row: ExternalPrediction): { home: number; draw: number; away: number } | null {
  if (row.probabilities) {
    const { home, draw, away } = row.probabilities;
    const total = home + draw + away || 1;
    return { home: home / total, draw: draw / total, away: away / total };
  }
  const o = row.odds;
  if (o?.home && o.draw && o.away) {
    const inv = 1 / o.home + 1 / o.draw + 1 / o.away;
    return { home: 1 / o.home / inv, draw: 1 / o.draw / inv, away: 1 / o.away / inv };
  }
  return null;
}

function SourceRow({ row }: { row: ExternalPrediction }) {
  const probs = normalized(row);
  return (
    <div className="ext-row">
      <div className="ext-source">
        <strong>{SOURCE_LABEL[row.source]}</strong>
        {row.league ? <span title={row.league}>{row.league}</span> : null}
      </div>
      <div className="ext-data">
        {probs ? (
          <div className="ext-prob">
            <ProbabilityBar home={probs.home} draw={probs.draw} away={probs.away} label={`${SOURCE_LABEL[row.source]}: home, draw and away chances`} />
            <div className="ext-prob-legend">
              <span>1 {pct(probs.home)}</span>
              <span>X {pct(probs.draw)}</span>
              <span>2 {pct(probs.away)}</span>
              {row.probabilities ? null : <span className="ext-derived">from odds</span>}
            </div>
          </div>
        ) : (
          <span className="ext-tip">{row.tip ?? "No probabilities published"}</span>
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
