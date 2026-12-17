import type {
  getFixturesByDate as serverFixtures,
  getH2H as serverH2H,
  getMatch as serverMatch,
  getStandings as serverStandings,
} from "./football.functions";

export type FixturesResult = Awaited<ReturnType<typeof serverFixtures>>;
export type MatchResult = Awaited<ReturnType<typeof serverMatch>>;
export type StandingsResult = Awaited<ReturnType<typeof serverStandings>>;
export type H2HResult = Awaited<ReturnType<typeof serverH2H>>;

async function getJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Request failed (${res.status}).`);
  return (await res.json()) as T;
}

export const getFixturesByDate = (input: { data: { date: string } }) =>
  getJson<FixturesResult>(`/api/fixtures?date=${encodeURIComponent(input.data.date)}`);

export const getMatch = (input: { data: { id: number } }) =>
  getJson<MatchResult>(`/api/match?id=${input.data.id}`);

export const getStandings = (input: { data: { league: number; season: number } }) =>
  getJson<StandingsResult>(`/api/standings?league=${input.data.league}&season=${input.data.season}`);

export const getH2H = (input: { data: { home: number; away: number } }) =>
  getJson<H2HResult>(`/api/h2h?home=${input.data.home}&away=${input.data.away}`);
