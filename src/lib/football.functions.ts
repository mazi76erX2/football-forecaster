import { createServerFn } from "./server-fn";
import { z } from "zod";
import { espnFixtures } from "./espn.server";
import { apiFootball, getLimitedUntil, QuotaError } from "./football.server";
import type { Match } from "./fixtures";

const LIVE = new Set(["1H", "HT", "2H", "ET", "BT", "P", "SUSP", "INT", "LIVE"]);
const DONE = new Set(["FT", "AET", "PEN", "AWD", "WO"]);
// EPL (39) and PSL (288) first: they are the competitions this product is built
// around, so they sort to the top of the league list every day.
const PRIORITY = [39, 288, 2, 3, 140, 135, 78, 61, 848, 1, 4, 5, 6, 9, 10, 32, 34, 36, 45, 48, 143, 137, 81, 66, 94, 88, 203, 253, 71, 128, 307];

type ApiFixture = any;

function toMatch(f: ApiFixture): Match {
  const s: string = f.fixture.status.short;
  const status: Match["status"] = LIVE.has(s) ? "live" : DONE.has(s) ? "finished" : "upcoming";
  const hasScore = f.goals.home !== null && f.goals.away !== null;
  const time = status === "live"
    ? (s === "HT" ? "HT" : s === "P" ? "PEN" : `${f.fixture.status.elapsed ?? ""}${f.fixture.status.extra ? `+${f.fixture.status.extra}` : ""}′`)
    : status === "finished" ? s
    : ["PST", "CANC", "ABD", "TBD"].includes(s) ? s
    : new Date(f.fixture.date).toISOString().slice(11, 16);
  const pr = PRIORITY.indexOf(f.league.id);
  return {
    id: f.fixture.id, league: f.league.name, country: f.league.country, home: f.teams.home.name, away: f.teams.away.name,
    homeMark: f.teams.home.name.slice(0, 1), awayMark: f.teams.away.name.slice(0, 1), homeColor: "ivory", awayColor: "ivory",
    homeLogo: f.teams.home.logo, awayLogo: f.teams.away.logo, leagueId: f.league.id, leaguePriority: pr === -1 ? 999 : pr,
    score: hasScore ? `${f.goals.home} : ${f.goals.away}` : "—", time, status, sport: "Football", stage: f.league.round,
    kickoff: f.fixture.date,
  };
}

export const getFixturesByDate = createServerFn({ method: "GET" })
  .inputValidator((d: unknown) => z.object({ date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/) }).parse(d))
  .handler(async ({ data }) => {
    try {
      const today = new Date().toISOString().slice(0, 10);
      const ttl = data.date === today ? 60_000 : data.date < today ? 6 * 3600_000 : 30 * 60_000;
      const list = await apiFootball<ApiFixture[]>("/fixtures", { date: data.date, timezone: "UTC" }, ttl);
      return { matches: list.map(toMatch), error: null as string | null, limitedUntil: getLimitedUntil(), updatedAt: Date.now(), source: "api-football" as const };
    } catch (e) {
      if (e instanceof QuotaError) {
        const fallback = await espnFixtures(data.date).catch(() => []);
        if (fallback.length) {
          return { matches: fallback, error: null as string | null, limitedUntil: e.resumesAt, updatedAt: Date.now(), source: "espn" as const };
        }
      }
      return { matches: [] as Match[], error: e instanceof QuotaError ? "Daily live-data limit reached." : e instanceof Error ? e.message : "Live data unavailable", limitedUntil: e instanceof QuotaError ? e.resumesAt : getLimitedUntil(), updatedAt: Date.now(), source: "api-football" as const };
    }
  });

export const getMatch = createServerFn({ method: "GET" })
  .inputValidator((d: unknown) => z.object({ id: z.coerce.number().int().positive() }).parse(d))
  .handler(async ({ data }) => {
    try {
      const [f] = await apiFootball<ApiFixture[]>("/fixtures", { id: data.id, timezone: "UTC" }, 60_000);
      if (!f) return { match: null, error: "Match not found.", limitedUntil: getLimitedUntil() };
      const match = toMatch(f);
      const ttl = match.status === "live" ? 60_000 : match.status === "finished" ? 6 * 3600_000 : 10 * 60_000;
      return {
        match: { ...match, venue: f.fixture.venue?.name as string | null, referee: f.fixture.referee as string | null, homeId: f.teams.home.id as number, awayId: f.teams.away.id as number, season: f.league.season as number, hasStandings: !!f.league.standings },
        events: (f.events ?? []).map((e: any) => ({ minute: e.time.elapsed as number, extra: e.time.extra as number | null, side: e.team.id === f.teams.home.id ? "home" : "away", type: e.type as string, detail: e.detail as string, player: e.player?.name as string | null, assist: e.assist?.name as string | null })) as { minute: number; extra: number | null; side: "home" | "away"; type: string; detail: string; player: string | null; assist: string | null }[],
        lineups: (f.lineups ?? []).map((l: any) => ({ team: l.team.name as string, formation: l.formation as string | null, coach: l.coach?.name as string | null, starters: l.startXI.map((p: any) => ({ number: p.player.number, name: p.player.name, pos: p.player.pos, grid: p.player.grid })), bench: l.substitutes.map((p: any) => ({ number: p.player.number, name: p.player.name, pos: p.player.pos })) })) as { team: string; formation: string | null; coach: string | null; starters: { number: number; name: string; pos: string; grid: string | null }[]; bench: { number: number; name: string; pos: string }[] }[],
        stats: (() => {
          const [h, a] = f.statistics ?? [];
          if (!h || !a) return [] as { label: string; home: string; away: string }[];
          return h.statistics.map((s: any, i: number) => ({ label: s.type as string, home: String(s.value ?? 0), away: String(a.statistics[i]?.value ?? 0) })) as { label: string; home: string; away: string }[];
        })(),
        error: null as string | null, limitedUntil: getLimitedUntil(),
      };
    } catch (e) {
      return { match: null, error: e instanceof QuotaError ? "Daily live-data limit reached." : e instanceof Error ? e.message : "Live data unavailable", limitedUntil: e instanceof QuotaError ? e.resumesAt : getLimitedUntil() };
    }
  });

export const getStandings = createServerFn({ method: "GET" })
  .inputValidator((d: unknown) => z.object({ league: z.coerce.number().int(), season: z.coerce.number().int() }).parse(d))
  .handler(async ({ data }) => {
    try {
      const [res] = await apiFootball<any[]>("/standings", { league: data.league, season: data.season }, 3 * 3600_000);
      const groups = (res?.league?.standings ?? []) as any[][];
      return { groups: groups.map(g => g.map(r => ({ rank: r.rank as number, team: r.team.name as string, teamId: r.team.id as number, logo: r.team.logo as string, p: r.all.played as number, w: r.all.win as number, d: r.all.draw as number, l: r.all.lose as number, gd: r.goalsDiff as number, pts: r.points as number, group: r.group as string }))), error: null as string | null, limitedUntil: getLimitedUntil() };
    } catch (e) {
      return { groups: [], error: e instanceof QuotaError ? "Daily live-data limit reached." : e instanceof Error ? e.message : "Standings unavailable", limitedUntil: e instanceof QuotaError ? e.resumesAt : getLimitedUntil() };
    }
  });

export const getH2H = createServerFn({ method: "GET" })
  .inputValidator((d: unknown) => z.object({ home: z.coerce.number().int(), away: z.coerce.number().int() }).parse(d))
  .handler(async ({ data }) => {
    try {
      const list = await apiFootball<ApiFixture[]>("/fixtures/headtohead", { h2h: `${data.home}-${data.away}` }, 12 * 3600_000);
      return { games: [...list].sort((a, b) => b.fixture.timestamp - a.fixture.timestamp).slice(0, 10).map(f => ({ id: f.fixture.id as number, date: f.fixture.date as string, league: f.league.name as string, home: f.teams.home.name as string, away: f.teams.away.name as string, homeId: f.teams.home.id as number, awayId: f.teams.away.id as number, hg: f.goals.home as number | null, ag: f.goals.away as number | null })), error: null as string | null, limitedUntil: getLimitedUntil() };
    } catch (e) {
      return { games: [], error: e instanceof QuotaError ? "Daily live-data limit reached." : e instanceof Error ? e.message : "Head-to-head unavailable", limitedUntil: e instanceof QuotaError ? e.resumesAt : getLimitedUntil() };
    }
  });
