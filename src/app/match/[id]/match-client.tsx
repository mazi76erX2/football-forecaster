"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { queryOptions, useQuery } from "@tanstack/react-query";
import { ChevronLeft } from "lucide-react";
import { flagFor } from "@/lib/fixtures";
import { getH2H, getMatch, getStandings } from "@/lib/football.client";
import { LimitBanner, pausedInterval } from "@/components/LimitBanner";
import { resolveMatch } from "@/lib/match-fallback";
import { PredictionCard, OddsCard } from "@/components/Predictions";
import { ExternalPredictions } from "@/components/ExternalPredictions";

const tabs = ["summary", "predict", "lineups", "table", "h2h", "stats"] as const;
type Tab = (typeof tabs)[number];
const tabLabel: Record<Tab, string> = { summary: "Summary", predict: "Predictions & odds", lineups: "Line-ups", table: "Table", h2h: "H2H", stats: "Stats" };

const lastGood = new Map<string, Awaited<ReturnType<typeof getMatch>> & { savedAt: number }>();
const matchQuery = (id: string) => queryOptions({
  queryKey: ["match", id],
  queryFn: async () => {
    const r = await getMatch({ data: { id: Number(id) } });
    return resolveMatch(lastGood, id, r);
  },
  staleTime: 30_000,
  refetchInterval: q => pausedInterval(q.state.data?.limitedUntil) ?? (q.state.data?.match?.status === "live" ? 60_000 : false),
});

type Data = Awaited<ReturnType<typeof getMatch>>;
type Full = Extract<Data, { events: unknown }>;
type M = NonNullable<Full["match"]>;

function Logo({ src }: { src?: string | undefined }) {
  return src ? <img src={src} alt="" className="team-logo" width={54} height={54} /> : <span className="team-mark team-mark--ivory" />;
}

function MatchPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const searchParams = useSearchParams();
  const tabParam = searchParams.get("tab");
  const tab: Tab = tabs.includes(tabParam as Tab) ? (tabParam as Tab) : "summary";
  const { data, dataUpdatedAt, isLoading } = useQuery(matchQuery(id));
  if (isLoading) return <div className="mp"><div className="mp-body" role="status" aria-label="Loading match"><div className="mp-card"><span className="skeleton" style={{ display: "block", height: 14, width: "45%" }} /><span className="skeleton" style={{ display: "block", height: 34, width: "70%", marginTop: 16 }} /><span className="skeleton" style={{ display: "block", height: 14, width: "90%", marginTop: 16 }} /></div></div></div>;
  if (!data || !data.match || !("events" in data)) return <div className="mp"><div className="mp-body">{data?.limitedUntil ? <LimitBanner resumesAt={data.limitedUntil} /> : <div className="mp-card mp-empty">{data?.error ?? "Match unavailable."} <Link href="/">Back to scores</Link></div>}<Link href="/" className="mp-note">Back to scores</Link></div></div>;
  const d = data as Full;
  const m = d.match as M;
  const statusText = m.status === "live" ? `LIVE · ${m.time}` : m.status === "finished" ? "FULL TIME" : m.time.includes(":") ? `KICK-OFF ${m.time} UTC` : m.time;
  return (
    <div className="mp">
      <header className="mp-top">
        <div className="mp-top-inner">
          <div className="mp-bar"><Link href="/" className="mp-back"><ChevronLeft size={16} /> All scores</Link>{m.status === "live" && <span className="mp-demo">{data.limitedUntil ? "LIVE · updates paused" : "LIVE · auto-updating"}</span>}</div>
          <div className="mp-league">{flagFor(m.country)} · {m.league}{m.stage ? ` · ${m.stage}` : ""}</div>
          <div className="mp-score">
            <div><Logo src={m.homeLogo} />{m.home}</div>
            <div className="mp-result"><span>{statusText}</span><strong>{m.score}</strong></div>
            <div><Logo src={m.awayLogo} />{m.away}</div>
          </div>
          <nav className="mp-tabs" aria-label="Match sections">
            {tabs.map(t => <Link key={t} href={`/match/${id}?tab=${t}`} className={`mp-tab ${tab === t ? "mp-tab-active" : ""}`}>{tabLabel[t]}</Link>)}
          </nav>
        </div>
      </header>
      <main className="mp-body">
        {data.limitedUntil && <LimitBanner resumesAt={data.limitedUntil} lastUpdated={data.savedAt} />}
        {tab === "summary" && <Summary d={d} m={m} />}
        {tab === "predict" && <PredictTab m={m} />}
        {tab === "lineups" && (d.lineups.length ? <div className="mp-lineups">{d.lineups.map(l => <LineupCard key={l.team} l={l} />)}</div> : <Empty text="Line-ups are usually published about an hour before kick-off." />)}
        {tab === "table" && <TableCard m={m} />}
        {tab === "h2h" && <H2H m={m} />}
        {tab === "stats" && <Stats d={d} />}
        <p className="mp-note">Data from API-Football{m.venue ? ` · ${m.venue}` : ""}{m.referee ? ` · Referee: ${m.referee}` : ""} · Updated {new Date(dataUpdatedAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</p>
      </main>
    </div>
  );
}

const Empty = ({ text }: { text: string }) => <div className="mp-card mp-empty">{text}</div>;

function Summary({ d, m }: { d: Full; m: M }) {
  if (m.status === "upcoming") return <Empty text={`The match hasn't started yet${m.time.includes(":") ? ` — kick-off at ${m.time} UTC` : ""}.`} />;
  if (!d.events.length) return <Empty text="No match events yet." />;
  const label = (t: string, detail: string) => (t === "Goal" ? (detail === "Own Goal" ? "Own goal" : detail === "Penalty" ? "Penalty" : "Goal") : t === "Card" ? detail : t === "subst" ? "Sub" : t === "Var" ? "VAR" : t);
  const row = (e: Full["events"][number], i: number) => {
    const text = <><strong>{label(e.type, e.detail)}{e.player ? ` · ${e.player}` : e.type === "Goal" ? ` (${e.detail})` : ""}</strong>{e.assist && <small>{e.type === "subst" ? `Off: ${e.assist}` : `Assist: ${e.assist}`}</small>}</>;
    return <div className="mp-event" key={i}><div>{e.side === "home" && text}</div><div className="mp-event-min">{e.minute}{e.extra ? `+${e.extra}` : ""}′</div><div className="mp-event-away">{e.side === "away" && text}</div></div>;
  };
  const first = d.events.filter(e => e.minute <= 45);
  const second = d.events.filter(e => e.minute > 45 && e.minute <= 90);
  const extra = d.events.filter(e => e.minute > 90);
  return <section className="mp-card"><h2>Match events</h2><div className="mp-period">FIRST HALF</div>{first.map(row)}{second.length > 0 && <><div className="mp-period">SECOND HALF</div>{second.map(row)}</>}{extra.length > 0 && <><div className="mp-period">EXTRA TIME</div>{extra.map(row)}</>}{m.status === "finished" && <div className="mp-period">FULL TIME · {m.score}</div>}</section>;
}

function LineupCard({ l }: { l: Full["lineups"][number] }) {
  const rows = new Map<number, typeof l.starters>();
  l.starters.forEach((p, i) => { const r = p.grid ? Number(p.grid.split(":")[0]) : i === 0 ? 1 : 2; rows.set(r, [...(rows.get(r) ?? []), p]); });
  const lines = [...rows.entries()].sort((a, b) => a[0] - b[0]).map(([, ps]) => ps);
  return (
    <section className="mp-card">
      <h2>{l.team}{l.formation ? ` · ${l.formation}` : ""}</h2>
      <div className="mp-pitch">{lines.map((line, i) => <div className="mp-line" key={i}>{line.map(p => <div className="mp-player" key={`${p.number}-${p.name}`}><b>{p.number}</b>{p.name}</div>)}</div>)}</div>
      <h2 style={{ marginTop: 18 }}>Substitutes</h2>
      <ul className="mp-list">{l.bench.map(p => <li key={`${p.number}-${p.name}`}><span>{p.number}</span><span>{p.name}</span></li>)}{l.coach && <li><span /><span>Coach: {l.coach}</span></li>}</ul>
    </section>
  );
}

function TableCard({ m }: { m: M }) {
  const q = useQuery({ queryKey: ["standings", m.leagueId, m.season], queryFn: () => getStandings({ data: { league: m.leagueId!, season: m.season } }), enabled: !!m.leagueId && m.hasStandings, staleTime: 3600_000 });
  if (!m.hasStandings) return <Empty text="This competition has no league table." />;
  if (q.isLoading) return <Empty text="Loading table…" />;
  if (q.data?.limitedUntil && !q.data.groups.length) return <LimitBanner resumesAt={q.data.limitedUntil} />;
  if (q.data?.error || !q.data?.groups.length) return <Empty text={q.data?.error ?? "Table not available for this competition."} />;
  const groups = q.data.groups.filter(g => g.some(r => r.teamId === m.homeId || r.teamId === m.awayId));
  return <>{(groups.length ? groups : q.data.groups).map((g, gi) => (
    <section className="mp-card" style={{ overflowX: "auto" }} key={gi}>
      <h2>{g[0]?.group ?? m.league}</h2>
      <table className="mp-table">
        <thead><tr><th>#</th><th>Team</th><th className="num">P</th><th className="num">W</th><th className="num">D</th><th className="num">L</th><th className="num">GD</th><th className="num">Pts</th></tr></thead>
        <tbody>{g.map(r => <tr key={r.teamId} className={r.teamId === m.homeId || r.teamId === m.awayId ? "hl" : ""}><td>{r.rank}</td><td>{r.team}</td><td className="num">{r.p}</td><td className="num">{r.w}</td><td className="num">{r.d}</td><td className="num">{r.l}</td><td className="num">{r.gd > 0 ? "+" : ""}{r.gd}</td><td className="num"><strong>{r.pts}</strong></td></tr>)}</tbody>
      </table>
    </section>
  ))}</>;
}

function H2H({ m }: { m: M }) {
  const q = useQuery({ queryKey: ["h2h", m.homeId, m.awayId], queryFn: () => getH2H({ data: { home: m.homeId, away: m.awayId } }), staleTime: 3600_000 });
  if (q.isLoading) return <Empty text="Loading head-to-head…" />;
  if (q.data?.limitedUntil && !q.data.games.length) return <LimitBanner resumesAt={q.data.limitedUntil} />;
  const games = (q.data?.games ?? []).filter(g => g.hg !== null && g.id !== m.id);
  if (q.data?.error || !games.length) return <Empty text={q.data?.error ?? "These teams haven't met recently."} />;
  const t = games.reduce((acc, g) => { if (g.hg === g.ag) acc.d++; else if ((g.hg! > g.ag! ? g.homeId : g.awayId) === m.homeId) acc.h++; else acc.a++; return acc; }, { h: 0, d: 0, a: 0 });
  return (
    <section className="mp-card">
      <h2>Head-to-head · last {games.length} meetings</h2>
      <div className="mp-h2h-sum"><div><strong>{t.h}</strong><span>{m.home} wins</span></div><div><strong>{t.d}</strong><span>Draws</span></div><div><strong>{t.a}</strong><span>{m.away} wins</span></div></div>
      {games.map(g => <div className="mp-h2h-row" key={g.id}><small>{new Date(g.date).toLocaleDateString([], { day: "numeric", month: "short", year: "numeric" })}</small><span>{g.home}</span><b>{g.hg} : {g.ag}</b><span>{g.away}</span></div>)}
    </section>
  );
}

function Stats({ d }: { d: Full }) {
  if (!d.stats.length) return <Empty text="Stats appear once the match is underway." />;
  return (
    <section className="mp-card">
      <h2>Match stats</h2>
      {d.stats.map(s => {
        const h = parseFloat(s.home) || 0, a = parseFloat(s.away) || 0, total = h + a || 1;
        return <div className="mp-stat" key={s.label}><div className="mp-stat-head"><span>{s.home}</span><span>{s.label}</span><span>{s.away}</span></div><div className="mp-stat-bar"><i style={{ flex: h / total || 0.001 }} /><i style={{ flex: a / total || 0.001 }} /></div></div>;
      })}
    </section>
  );
}

function PredictTab({ m }: { m: M }) {
  return <><PredictionCard fixtureId={m.id} home={m.home} away={m.away} withOdds /><ExternalPredictions home={m.home} away={m.away} /><OddsCard fixtureId={m.id} home={m.home} away={m.away} /></>;
}

export default MatchPage;
