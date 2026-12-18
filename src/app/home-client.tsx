"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Activity, ArrowRight, Bell, CalendarDays, Check, ChevronLeft, ChevronRight, Circle, CircleDot, CircleHelp, Crosshair, Dribbble, Globe2, Menu, Search, Settings2, Star, Trophy, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { LimitBanner, pausedInterval } from "@/components/LimitBanner";
import { flagFor, sports, type Match, type Sport } from "@/lib/fixtures";
import { getFixturesByDate } from "@/lib/football.client";
import { PredictionCard, RowPrediction, predictionsQuery } from "@/components/Predictions";
import { useTheme } from "@/hooks/use-theme";
import { Badge } from "@/components/ingot/badge";
import { EmptyState } from "@/components/ingot/empty-state";
import { SegmentedControl } from "@/components/ingot/segmented-control";

const footballImage = "/football-editorial.jpg";

const sportIcons = { Football: CircleDot, Basketball: Dribbble, Tennis: Circle, Hockey: Crosshair, Cricket: Trophy };
const dateLabel = (offset: number) => {
  const date = new Date();
  date.setDate(date.getDate() + offset);
  return { day: new Intl.DateTimeFormat("en", { weekday: "short" }).format(date), number: date.getDate(), month: new Intl.DateTimeFormat("en", { month: "short" }).format(date) };
};

function TeamMark({ mark, color, logo }: { mark: string; color: string; logo?: string | undefined }) {
  if (logo) return <img src={logo} alt="" className="team-logo" width={22} height={22} loading="lazy" />;
  return <span className={`team-mark team-mark--${color}`} aria-hidden="true">{mark}</span>;
}

function Index() {
  const [sport, setSport] = useState<Sport>("Football");
  const [view, setView] = useState<"Scores" | "News" | "Favourites">("Scores");
  const [filter, setFilter] = useState<"All matches" | "Live now">("All matches");
  const [league, setLeague] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [favorites, setFavorites] = useState<number[]>([]);
  const [selected, setSelected] = useState<Match | null>(null);
  const [dateOffset, setDateOffset] = useState(0);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [showSearch, setShowSearch] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [compact, setCompact] = useState(false);
  const { theme, setTheme } = useTheme();
  const today = dateLabel(dateOffset);
  const dateISO = (() => { const d = new Date(); d.setUTCDate(d.getUTCDate() + dateOffset); return d.toISOString().slice(0, 10); })();
  const qc = useQueryClient();
  const live = useQuery({
    queryKey: ["fixtures", dateISO],
    queryFn: async () => {
      const r = await getFixturesByDate({ data: { date: dateISO } });
      const prev = qc.getQueryData<typeof r>(["fixtures", dateISO]);
      // Rate-limited with nothing cached on the server: keep what this browser already has.
      if (r.limitedUntil && !r.matches.length && prev?.matches.length) return { ...prev, error: null, limitedUntil: r.limitedUntil };
      return r;
    },
    enabled: sport === "Football",
    retry: 2,
    refetchInterval: q => pausedInterval(q.state.data?.limitedUntil) ?? (q.state.data?.error ? 30_000 : q.state.data?.matches.some(m => m.status === "live") ? 60_000 : dateOffset === 0 ? 5 * 60_000 : false),
    staleTime: 30_000,
  });
  const all: Match[] = sport === "Football" ? live.data?.matches ?? [] : [];
  const preds = useQuery(predictionsQuery(all.slice(0, 200).map(m => m.id)));
  const topLeagues = [...new Map([...all].sort((a, b) => (a.leaguePriority ?? 999) - (b.leaguePriority ?? 999)).map(m => [`${m.league}__${m.country}`, { key: `${m.league}__${m.country}`, name: m.league, country: m.country }])).values()].slice(0, 10);
  const visible = useMemo(() => all.filter(match => (!league || `${match.league}__${match.country}` === league) && (filter !== "Live now" || match.status === "live") && (view !== "Favourites" || favorites.includes(match.id)) && `${match.home} ${match.away} ${match.league}`.toLowerCase().includes(query.toLowerCase())), [all, league, filter, view, favorites, query]);
  const grouped = Object.entries(visible.reduce<Record<string, Match[]>>((groups, match) => { (groups[`${match.league}__${match.country}`] ??= []).push(match); return groups; }, {})).sort((a, b) => (a[1][0]!.leaguePriority ?? 999) - (b[1][0]!.leaguePriority ?? 999)).map(([k, v]) => [k, v] as [string, Match[]]);
  const toggleFavorite = (id: number) => setFavorites(current => current.includes(id) ? current.filter(item => item !== id) : [...current, id]);
  const changeSport = (next: Sport) => { setSport(next); setLeague(null); setView("Scores"); setFilter("All matches"); setSelected(null); };
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      setSelected(null); setShowSearch(false); setShowSettings(false); setShowNotifications(false); setMobileMenu(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return <div className={`site-shell ${compact ? "compact" : ""}`}>
    <header className="topbar">
      <div className="topbar-inner">
        <div className="brand" aria-label="Scoreline home"><span className="brand-symbol"><Activity size={21} strokeWidth={3} /></span><span>SCORE<span className="brand-light">LINE</span><span className="brand-dot">.</span></span></div>
        <nav className="main-nav" aria-label="Main navigation">
          {(["Scores", "News", "Favourites"] as const).map(item => <Button key={item} variant="ghost" className={`nav-item ${view === item ? "nav-item-active" : ""}`} onClick={() => { setView(item); setLeague(null); setSelected(null); }}>{item === "Favourites" && <Star size={16} />}{item}</Button>)}
        </nav>
        <div className="topbar-actions">
          <span className="demo-label">{sport === "Football" ? (live.data?.source === "espn" ? "ESPN FALLBACK" : live.data?.limitedUntil ? "UPDATES PAUSED" : live.data?.error ? "FEED OFFLINE" : "LIVE FEED") : "COMING SOON"}</span>
          <Button variant="ghost" size="icon" aria-label="Search matches" title="Search matches" className="header-icon" onClick={() => setShowSearch(!showSearch)}><Search size={19} /></Button>
          <Button variant="ghost" size="icon" aria-label="Notifications" title="Notifications" className="header-icon" onClick={() => { setShowNotifications(!showNotifications); setShowSettings(false); }}><Bell size={19} /></Button>
          <Button variant="ghost" size="icon" aria-label="Display settings" title="Display settings" className="header-icon" onClick={() => { setShowSettings(!showSettings); setShowNotifications(false); }}><Settings2 size={19} /></Button>
          <Button variant="ghost" size="icon" aria-label="Open menu" className="mobile-menu-button" onClick={() => setMobileMenu(!mobileMenu)}><Menu size={21} /></Button>
        </div>
        {showNotifications && <div className="header-popover"><div className="popover-title">Notifications</div><p>Follow a match with the star button to keep it close. Score alerts are not available in this demo.</p></div>}
        {showSettings && <div className="header-popover settings-popover"><div className="popover-title">Display settings</div><label><span>Compact match rows</span><input type="checkbox" checked={compact} onChange={e => setCompact(e.target.checked)} /></label><div className="theme-setting"><span>Appearance</span><div className="theme-options" role="group" aria-label="Appearance">{(["system", "light", "dark"] as const).map(option => <button key={option} type="button" aria-pressed={theme === option} className={theme === option ? "theme-option theme-option-active" : "theme-option"} onClick={() => setTheme(option)}>{option}</button>)}</div></div></div>}
      </div>
    </header>
    {mobileMenu && <div className="mobile-nav">{(["Scores", "News", "Favourites"] as const).map(item => <Button variant="ghost" key={item} onClick={() => { setView(item); setMobileMenu(false); }}>{item}</Button>)}</div>}
    {showSearch && <div className="global-search"><div className="global-search-inner"><Search size={19} /><input autoFocus value={query} onChange={e => setQuery(e.target.value)} placeholder="Search teams and competitions" aria-label="Search teams and competitions" /><Button variant="ghost" size="icon" aria-label="Close search" onClick={() => { setShowSearch(false); setQuery(""); }}><X size={19} /></Button></div></div>}
    <main className="page-wrap">
      <div className="sport-nav" role="tablist" aria-label="Sports">{sports.map(item => { const Icon = sportIcons[item]; return <Button role="tab" aria-selected={sport === item} variant="ghost" key={item} className={`sport-tab ${sport === item ? "sport-tab-active" : ""}`} onClick={() => changeSport(item)}><Icon size={17} />{item}</Button>; })}</div>
      <div className="page-heading"><div><h1>{view === "Favourites" ? "Your favourites" : view === "News" ? "The latest." : "Every match. One place."}</h1><p>{view === "Favourites" ? "The matches you've saved, all in one place." : view === "News" ? "Stories from the world of sport." : `Scores, fixtures and moments from across ${sport.toLowerCase()}.`}</p></div><div className="heading-stat"><span className="stat-number">{all.filter(m => m.status === "live").length.toString().padStart(2, "0")}</span><span className="stat-caption">LIVE MATCHES<br />IN {sport.toUpperCase()}</span></div></div>
      {view === "News" ? <section className="news-grid" aria-label="Sports stories"><div className="news-feature"><img src={footballImage} alt="Football match under stadium lights" width={1200} height={900} /><div className="news-overlay"><h2>The game never stops.</h2><p>All the fixtures and stories that matter, in one place.</p><Button onClick={() => setView("Scores")} className="news-cta">Explore scores <ArrowRight size={16} /></Button></div></div><div className="news-side"><h3>Stay close to every match.</h3><p>Keep an eye on the action across football, basketball, tennis and more.</p><Button variant="outline" onClick={() => setView("Scores")}>View matches <ArrowRight size={16} /></Button></div></section> : <div className="content-grid">
        <aside className="sidebar">
          <div className="side-head"><span>Discover</span></div>
          <Button variant="ghost" className={`side-link ${!league && view !== "Favourites" ? "side-link-active" : ""}`} onClick={() => { setLeague(null); setView("Scores"); }}><Globe2 size={17} /> All matches </Button>
          <Button variant="ghost" className={`side-link ${view === "Favourites" ? "side-link-active" : ""}`} onClick={() => { setView("Favourites"); setLeague(null); }}><Star size={17} /> Favourites <span className="side-count">{favorites.length}</span></Button>
          <div className="side-divider" /><div className="side-section-title">Top competitions</div>
          {topLeagues.map(item => <Button variant="ghost" key={item.key} className={`side-league ${league === item.key ? "side-league-active" : ""}`} onClick={() => { setLeague(league === item.key ? null : item.key); setView("Scores"); }}><span className="league-flag">{flagFor(item.country)}</span><span title={item.name}>{item.name}</span></Button>)}
          <div className="side-divider" /><div className="side-section-title">Explore more</div>
          <Button variant="ghost" className="side-link" onClick={() => { setLeague(null); setQuery(""); setView("Scores"); }}><Trophy size={17} /> All competitions </Button>
          <div className="side-promo"><strong>All the action.<br />Zero distractions.</strong><p>Your matchday, your way.</p></div>
        </aside>
        <section className="scores-column" aria-label="Match scores">
          <div className="score-toolbar"><div className="toolbar-title"><h2>{view === "Favourites" ? "Saved matches" : (league ? league.split("__")[0] : null) ?? `${sport} scores`}</h2></div><div className="toolbar-search"><Search size={17} /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search matches" aria-label="Search matches" />{query && <Button variant="ghost" size="icon" aria-label="Clear search" onClick={() => setQuery("")}><X size={15} /></Button>}</div></div>
          <div className="date-strip"><Button variant="ghost" size="icon" aria-label="Previous day" onClick={() => setDateOffset(value => value - 1)}><ChevronLeft size={19} /></Button>{[-2, -1, 0, 1, 2].map(delta => { const d = dateLabel(dateOffset + delta); return <Button variant="ghost" key={delta} className={`date-item ${delta === 0 ? "date-active" : ""}`} onClick={() => setDateOffset(dateOffset + delta)}><span>{d.day}</span><strong>{d.number}</strong><span>{d.month}</span></Button>; })}<Button variant="ghost" size="icon" aria-label="Next day" onClick={() => setDateOffset(value => value + 1)}><ChevronRight size={19} /></Button><Button variant="ghost" size="icon" aria-label="Go to today" title="Go to today" className="calendar-button" onClick={() => setDateOffset(0)}><CalendarDays size={18} /></Button></div>
          {sport === "Football" && live.data?.limitedUntil && !live.data.error && live.data.source !== "espn" && <LimitBanner resumesAt={live.data.limitedUntil} lastUpdated={live.data.updatedAt} />}<div className="filter-row"><SegmentedControl aria-label="Match filter" options={["All matches", "Live now"]} value={filter} onChange={(v) => setFilter(v as "All matches" | "Live now")} /><span className="date-summary"><CalendarDays size={15} /> {dateOffset === 0 ? "Today" : `${today.day}, ${today.number} ${today.month}`}</span></div>
          {sport !== "Football" ? <EmptyState icon={<CalendarDays size={22} />} title={`${sport} is coming soon`} description="Live scores are available for football right now." action={<Button variant="outline" onClick={() => changeSport("Football")}>Go to football</Button>} /> : live.isLoading ? <div className="match-skeleton" role="status" aria-label="Loading live scores">{[0, 1, 2].map(i => <div className="match-skeleton-row" key={i}><span className="skeleton" /><span className="skeleton" /><span className="skeleton" /></div>)}</div> : live.data?.error && live.data.limitedUntil ? <LimitBanner resumesAt={live.data.limitedUntil} /> : live.data?.error ? <EmptyState icon={<CircleHelp size={22} />} title="Live scores unavailable" description={live.data.error} action={<Button variant="outline" onClick={() => live.refetch()}>Try again</Button>} /> : grouped.length ? grouped.map(([groupKey, matches]) => <div className="league-group" key={groupKey}><div className="league-heading"><div className="league-heading-left"><span className="league-heading-flag">{flagFor(matches[0]!.country)}</span><div><strong>{groupKey.split("__")[0]}</strong><span>{matches[0]!.country}{matches[0]!.stage ? ` · ${matches[0]!.stage}` : ""}</span></div></div><Badge variant="outline">{matches.length} {matches.length === 1 ? "match" : "matches"}</Badge></div><div className="match-list">{matches.map(match => <div className={`match-row ${selected?.id === match.id ? "match-row-selected" : ""}`} key={match.id}><Button variant="ghost" className="match-open" onClick={() => setSelected(selected?.id === match.id ? null : match)} aria-label={`View ${match.home} versus ${match.away}`}><span className={`match-time ${match.status === "live" ? "time-live" : ""}`}>{match.time}</span><span className="match-teams"><span><TeamMark mark={match.homeMark} color={match.homeColor} logo={match.homeLogo} />{match.home}</span><span><TeamMark mark={match.awayMark} color={match.awayColor} logo={match.awayLogo} />{match.away}</span></span><RowPrediction p={preds.data?.predictions[match.id]} /><span className={`match-score ${match.status === "live" ? "score-live" : ""}`}>{match.score}</span><ChevronRight size={17} className="match-arrow" /></Button><Button variant="ghost" size="icon" className={`favorite-button ${favorites.includes(match.id) ? "is-favorite" : ""}`} title={favorites.includes(match.id) ? "Remove from favourites" : "Add to favourites"} aria-label={favorites.includes(match.id) ? `Remove ${match.home} versus ${match.away} from favourites` : `Add ${match.home} versus ${match.away} to favourites`} onClick={() => toggleFavorite(match.id)}><Star size={18} fill={favorites.includes(match.id) ? "currentColor" : "none"} /></Button></div>)}</div></div>) : <div className="empty-state"><div className="empty-icon">{view === "Favourites" ? <Star size={24} /> : <CalendarDays size={24} />}</div><h3>{view === "Favourites" ? "No favourites yet" : query ? "No matches found" : "No matches here"}</h3><p>{view === "Favourites" ? "Star a match to add it here." : query ? "Try a different team or competition." : "Try another filter, day or competition."}</p>{(dateOffset !== 0 || filter === "Live now" || league) && <Button variant="outline" onClick={() => { setDateOffset(0); setFilter("All matches"); setLeague(null); }}>Show all matches</Button>}</div>}
          {sport === "Football" && live.data && !live.data.error && <div className="demo-note"><CircleHelp size={15} /> Live data from {live.data.source === "espn" ? "ESPN (fallback)" : "API-Football"}. {live.data.limitedUntil ? "Primary feed paused ·" : "Scores refresh every minute during live matches ·"} Last updated {new Date(live.dataUpdatedAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })} (times in UTC).</div>}
        </section>
        <aside className="right-rail"><div className="feature-card"><img src={footballImage} alt="Football match in a packed stadium" width={1200} height={900} /><div className="feature-content"><h3>There’s nothing quite like matchday.</h3><p>The moments that matter, all in one place.</p><Button variant="ghost" onClick={() => setView("News")}>Explore stories <ArrowRight size={16} /></Button></div></div><div className="quick-look"><div><span><strong>Live right now</strong><small>Follow the action as it unfolds</small></span><span className="quick-value">{all.filter(m => m.status === "live").length}</span></div><div><span><strong>Coming up</strong><small>Fixtures on the horizon</small></span><span className="quick-value">{all.filter(m => m.status === "upcoming").length}</span></div><div><span><strong>Your favourites</strong><small>Matches you've bookmarked</small></span><span className="quick-value">{favorites.length}</span></div></div><p className="rail-footnote">A fresh perspective on the beautiful game.</p></aside>
      </div>}
    </main>
    {selected && <div className="detail-backdrop" onClick={() => setSelected(null)}><aside className="detail-panel" onClick={e => e.stopPropagation()} aria-label="Match details" role="dialog" aria-modal="true"><div className="detail-top"><strong className="detail-title">Match details</strong><Button variant="ghost" size="icon" aria-label="Close match details" onClick={() => setSelected(null)}><X size={20} /></Button></div><div className="detail-league">{flagFor(selected.country)} {selected.league} · {selected.stage ?? selected.country}</div><div className="detail-teams"><div><TeamMark mark={selected.homeMark} color={selected.homeColor} logo={selected.homeLogo} /><strong>{selected.home}</strong></div><div className="detail-result"><span>{selected.status === "live" ? "LIVE" : selected.status === "finished" ? "FULL TIME" : "UPCOMING"}</span><strong>{selected.score}</strong><small>{selected.time}</small></div><div><TeamMark mark={selected.awayMark} color={selected.awayColor} logo={selected.awayLogo} /><strong>{selected.away}</strong></div></div><div className="detail-info"><div><span>Competition</span><strong>{selected.league}</strong></div><div><span>Status</span><strong>{selected.status === "live" ? "In progress" : selected.status === "finished" ? "Finished" : "Scheduled"}</strong></div><div><span>Sport</span><strong>{selected.sport}</strong></div></div>{!selected.external && <><div style={{ marginTop: 24 }}><PredictionCard fixtureId={selected.id} home={selected.home} away={selected.away} /></div><Link href={`/match/${selected.id}?tab=predict`} className="detail-full-link">Predictions & odds <ArrowRight size={16} /></Link><Link href={`/match/${selected.id}?tab=summary`} className="detail-full-link">Open full match page <ArrowRight size={16} /></Link></>}<Button variant="outline" className="detail-save" onClick={() => toggleFavorite(selected.id)}>{favorites.includes(selected.id) ? <Check size={17} /> : <Star size={17} />}{favorites.includes(selected.id) ? "Saved to favourites" : "Add to favourites"}</Button><p className="detail-disclaimer">Data from API-Football. Kick-off times shown in UTC.</p></aside></div>}
    <footer className="site-footer"><span>© SCORELINE. A modern scores concept.</span><span>Built for the love of the game.</span></footer>
  </div>;
}

export default Index;
