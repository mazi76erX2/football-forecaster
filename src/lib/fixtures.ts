// Shared match types and helpers. Football data comes live from API-Football.
export type Sport = "Football" | "Basketball" | "Tennis" | "Hockey" | "Cricket";
export type Match = { id: number; league: string; country: string; home: string; away: string; homeMark: string; awayMark: string; homeColor: string; awayColor: string; score: string; time: string; status: "live" | "finished" | "upcoming"; sport: Sport; stage?: string; homeLogo?: string; awayLogo?: string; leagueId?: number; leaguePriority?: number; kickoff?: string; external?: boolean };

export const sports: Sport[] = ["Football", "Basketball", "Tennis", "Hockey", "Cricket"];
export const leagues = [
  { name: "Premier League", country: "England", flag: "ENG" },
  { name: "Champions League", country: "Europe", flag: "EUR" },
  { name: "La Liga", country: "Spain", flag: "ESP" },
  { name: "Serie A", country: "Italy", flag: "ITA" },
  { name: "Bundesliga", country: "Germany", flag: "GER" },
  { name: "Ligue 1", country: "France", flag: "FRA" },
];

export const flagFor = (country: string) => ({ England: "ENG", Europe: "EUR", Spain: "ESP", Italy: "ITA", Germany: "GER", France: "FRA", "United States": "USA", International: "INT" })[country] ?? (country === "World" ? "INT" : country.slice(0, 3).toUpperCase());
