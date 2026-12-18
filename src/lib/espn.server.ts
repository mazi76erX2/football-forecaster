// Keyless fallback for EPL and PSL fixtures when the API-Football quota is out.
// ESPN's public scoreboard JSON needs no key, so it can keep the match list alive.
// Unofficial endpoint: check ESPN's terms before using it beyond personal research.
import type { Match } from "./fixtures";

const LEAGUES = [
  { path: "eng.1", leagueId: 39, league: "Premier League", country: "England", priority: 0 },
  { path: "rsa.1", leagueId: 288, league: "Premier Soccer League", country: "South Africa", priority: 1 },
] as const;

type EspnCompetitor = { homeAway: "home" | "away"; team: { displayName: string; logo?: string }; score?: string };
type EspnEvent = {
  id: string;
  date: string;
  competitions: { competitors: EspnCompetitor[] }[];
  status: { type: { state: string; shortDetail: string } };
};

const cache = new Map<string, { at: number; matches: Match[] }>();
const TTL = 60_000;

function toMatch(event: EspnEvent, league: (typeof LEAGUES)[number]): Match | null {
  const competitors = event.competitions[0]?.competitors ?? [];
  const home = competitors.find((c) => c.homeAway === "home");
  const away = competitors.find((c) => c.homeAway === "away");
  if (!home || !away) return null;

  const state = event.status.type.state;
  const status: Match["status"] = state === "in" ? "live" : state === "post" ? "finished" : "upcoming";
  const kickoff = new Date(event.date);
  return {
    id: -Number(event.id),
    league: league.league,
    country: league.country,
    home: home.team.displayName,
    away: away.team.displayName,
    homeMark: home.team.displayName.slice(0, 1),
    awayMark: away.team.displayName.slice(0, 1),
    homeColor: "ivory",
    awayColor: "ivory",
    ...(home.team.logo ? { homeLogo: home.team.logo } : {}),
    ...(away.team.logo ? { awayLogo: away.team.logo } : {}),
    leagueId: league.leagueId,
    leaguePriority: league.priority,
    score: status === "upcoming" ? "—" : `${home.score ?? 0} : ${away.score ?? 0}`,
    time: status === "upcoming" ? kickoff.toISOString().slice(11, 16) : event.status.type.shortDetail,
    status,
    sport: "Football",
    kickoff: event.date,
    external: true,
  };
}

export async function espnFixtures(date: string): Promise<Match[]> {
  const hit = cache.get(date);
  if (hit && Date.now() - hit.at < TTL) return hit.matches;

  const ymd = date.replaceAll("-", "");
  const lists = await Promise.all(
    LEAGUES.map(async (league) => {
      try {
        const res = await fetch(`https://site.api.espn.com/apis/site/v2/sports/soccer/${league.path}/scoreboard?dates=${ymd}`, {
          signal: AbortSignal.timeout(10_000),
        });
        if (!res.ok) return [];
        const json = (await res.json()) as { events?: EspnEvent[] };
        return (json.events ?? []).map((event) => toMatch(event, league)).filter((m): m is Match => m !== null);
      } catch {
        return [];
      }
    }),
  );
  const matches = lists.flat();
  cache.set(date, { at: Date.now(), matches });
  return matches;
}
