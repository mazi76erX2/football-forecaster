// Research-only parser: turns saved HTML from Forebet / PredictZ / WinDrawWin
// into one normalized shape so we can compare them with our Prediction type.
// Usage: bun research/prediction-sources/parse.ts pages/*.html [--out file.json]
import { readFileSync, writeFileSync } from "node:fs";
import { basename } from "node:path";
import * as cheerio from "cheerio";

type Source = "forebet" | "predictz" | "windrawwin";
type Outcome = "home" | "draw" | "away";

export type ResearchPrediction = {
  source: Source;
  league: string | null;
  kickoff: string | null;
  home: string;
  away: string;
  outcome: Outcome | null;
  score: string | null;
  probabilities: { home: number; draw: number; away: number } | null;
  odds: { home: number | null; draw: number | null; away: number | null } | null;
  /** Decimal odds for the provider's own suggested bet, when it is not a 1X2 price. */
  tipOdds: number | null;
  tip: string | null;
  url: string | null;
};

const clean = (s: string) => s.replace(/\s+/g, " ").trim();
const num = (s: string) => {
  const n = Number(clean(s).replace(/[^\d.+-]/g, ""));
  return Number.isFinite(n) ? n : null;
};

/** Some feeds send American odds ("-143", "+310"); convert those, keep decimal odds. */
const toDecimal = (raw: number) => {
  if (Math.abs(raw) < 100) return raw;
  return Math.round((raw > 0 ? 1 + raw / 100 : 1 + 100 / Math.abs(raw)) * 100) / 100;
};

const outcomeFrom = (value: string): Outcome | null => {
  const v = value.trim().toLowerCase();
  if (v === "1" || v === "home") return "home";
  if (v === "x" || v === "draw") return "draw";
  if (v === "2" || v === "away") return "away";
  return null;
};

function forebet(html: string): ResearchPrediction[] {
  const $ = cheerio.load(html);
  const rows: ResearchPrediction[] = [];
  $("div.rcnt").each((_, el) => {
    const r = $(el);
    const home = clean(r.find(".homeTeam [itemprop=name]").first().text());
    const away = clean(r.find(".awayTeam [itemprop=name]").first().text());
    if (!home || !away) return;
    const pcts = r.find(".fprc span").map((_, s) => num($(s).text())).get().filter((n): n is number => n !== null);
    const odds = r.find(".haodd span").map((_, s) => num($(s).text())).get().filter((n): n is number => n !== null).slice(0, 3).map(toDecimal);
    const tip = clean(r.find(".predict .forepr").text()) || null;
    rows.push({
      source: "forebet",
      league: clean(r.prevAll(".mleaguename").first().text()) || null,
      kickoff: clean(r.find(".tnms").text()).match(/\d{2}\/\d{2}\/\d{4} \d{2}:\d{2}/)?.[0] ?? null,
      home,
      away,
      outcome: tip ? outcomeFrom(tip) : null,
      score: clean(r.find(".predict .ex_sc").text()) || null,
      probabilities: pcts.length >= 3 ? { home: pcts[0]!, draw: pcts[1]!, away: pcts[2]! } : null,
      odds: odds.length === 3 ? { home: odds[0]!, draw: odds[1]!, away: odds[2]! } : null,
      tipOdds: null,
      tip,
      url: r.find(".tnmscn").attr("href") ?? null,
    });
  });
  return rows;
}

function predictz(html: string): ResearchPrediction[] {
  const $ = cheerio.load(html);
  const rows: ResearchPrediction[] = [];
  let league: string | null = null;
  $(".ptlg, .pttr.ptcnt").each((_, el) => {
    const r = $(el);
    if (r.is(".ptlg")) {
      league = clean(r.find("h2 a").first().text()).replace(/\s*Tips$/i, "") || null;
      return;
    }
    const home = clean(r.find(".ptmobh").first().text());
    const away = clean(r.find(".ptmoba").first().text());
    if (!home || !away) return;
    const tipRaw = clean(r.find(".ptprd").text()).replace(/MATCH PREVIEW$/i, "").trim();
    const tip = tipRaw.match(/^(Home|Draw|Away)\s+(\d+)-(\d+)/i);
    const odds = r.find(".ptodds").map((_, td) => num($(td).text())).get();
    rows.push({
      source: "predictz",
      league,
      kickoff: null,
      home,
      away,
      outcome: tip ? outcomeFrom(tip[1]!) : null,
      score: tip ? `${tip[2]}-${tip[3]}` : null,
      probabilities: null,
      odds: odds.length >= 3 ? { home: odds[0] ?? null, draw: odds[1] ?? null, away: odds[2] ?? null } : null,
      tipOdds: null,
      tip: tipRaw || null,
      url: null,
    });
  });
  return rows;
}

function windrawwin(html: string): ResearchPrediction[] {
  const $ = cheerio.load(html);
  const rows: ResearchPrediction[] = [];
  $("a.blklnk").each((_, el) => {
    const a = $(el);
    const href = a.attr("href") ?? "";
    const path = href.match(/\/tips\/([^/]+)\/([^/]+)\/(\d+)\/?$/);
    if (!path) return;
    const teams = clean(a.text()).split(/\s+v\s+/i);
    const row = a.closest("tr");
    const odds = num(row.find("td.sugbetodds").first().text());
    rows.push({
      source: "windrawwin",
      league: path[1] ?? null,
      kickoff: null,
      home: teams[0] ?? "",
      away: teams[1] ?? "",
      outcome: null,
      score: null,
      probabilities: null,
      odds: null,
      tipOdds: odds,
      tip: clean(row.find("td").eq(2).text()) || null,
      url: href,
    });
  });
  return rows;
}

const parsers: Record<Source, (html: string) => ResearchPrediction[]> = { forebet, predictz, windrawwin };

const args = process.argv.slice(2);
const outIndex = args.indexOf("--out");
const out = outIndex >= 0 ? args[outIndex + 1] : undefined;
const files = args.filter((_, i) => i !== outIndex && i !== outIndex + 1);

const all = files.flatMap((file) => {
  const source = (Object.keys(parsers) as Source[]).find((s) => basename(file).toLowerCase().startsWith(s));
  if (!source) {
    console.error(`skip ${file}: name it forebet*, predictz* or windrawwin*`);
    return [];
  }
  return parsers[source](readFileSync(file, "utf8"));
});

const counts = all.reduce<Record<string, number>>((acc, row) => ({ ...acc, [row.source]: (acc[row.source] ?? 0) + 1 }), {});
console.error("parsed:", counts);
const json = JSON.stringify(all, null, 2);
if (out) {
  writeFileSync(out, json + "\n");
  console.error("written:", out);
} else {
  console.log(json);
}
