// Server-only API-Football clients with in-memory + on-disk caches to protect the daily quotas.
// Two separate quotas: direct API-Football (scores) and API-Football via RapidAPI (odds).
// When a quota (100/day, resets 00:00 UTC) or per-minute limit is hit, we stop calling
// that provider until it resets and keep serving the last cached data.
import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";

export class QuotaError extends Error {
  constructor(public resumesAt: number) { super("Daily live-data limit reached."); }
}

export const nextUtcMidnight = (now = Date.now()) => { const d = new Date(now); d.setUTCHours(24, 0, 30, 0); return d.getTime(); };

type CacheEntry = { at: number; ttl: number; data: unknown };

const CACHE_DIR = process.env["API_CACHE_DIR"] ?? path.join(process.cwd(), ".cache", "api-football");
// Tests use mocked fetch and must not share state through the disk cache.
const DISK_CACHE = process.env["NODE_ENV"] !== "test";

const cachePath = (url: string) => path.join(CACHE_DIR, createHash("sha256").update(url).digest("hex") + ".json");

async function readDisk(url: string): Promise<CacheEntry | null> {
  if (!DISK_CACHE) return null;
  try {
    return JSON.parse(await readFile(cachePath(url), "utf8")) as CacheEntry;
  } catch {
    return null;
  }
}

async function writeDisk(url: string, entry: CacheEntry): Promise<void> {
  if (!DISK_CACHE) return;
  try {
    await mkdir(CACHE_DIR, { recursive: true });
    await writeFile(cachePath(url), JSON.stringify(entry));
  } catch {
    // Read-only filesystem (serverless): the in-memory cache still works.
  }
}

function makeClient(base: string, headers: () => Record<string, string> | null, label: string) {
  const cache = new Map<string, CacheEntry>();
  let blockedUntil = 0;
  const limitedUntil = () => (Date.now() < blockedUntil ? blockedUntil : null);

  async function call<T = any>(path: string, params: Record<string, string | number>, ttlMs: number): Promise<T> {
    const h = headers();
    if (!h) throw new Error(`${label} is not configured.`);
    const qs = new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)])).toString();
    const url = `${base}${path}?${qs}`;

    const memory = cache.get(url);
    const cached = memory && Date.now() - memory.at < memory.ttl ? memory : await readDisk(url);
    if (cached && Date.now() - cached.at < cached.ttl) {
      cache.set(url, cached);
      return cached.data as T;
    }

    const lastGood = async (): Promise<T | null> => {
      if (memory) return memory.data as T;
      const stale = await readDisk(url);
      return stale ? (stale.data as T) : null;
    };
    const limit = async (): Promise<T> => {
      const stale = await lastGood();
      if (stale !== null) return stale;
      throw new QuotaError(blockedUntil);
    };

    if (limitedUntil()) return limit();

    const res = await fetch(url, { headers: h });
    if (res.status === 429) {
      blockedUntil = Math.max(blockedUntil, Date.now() + 60_000);
      return limit();
    }
    if (!res.ok) {
      const body = await res.text();
      console.error(`${label} ${res.status}: ${body}`);
      const stale = await lastGood();
      if (stale !== null) return stale;
      throw new Error(`Live data provider error (${res.status}).`);
    }
    if (res.headers.get("x-ratelimit-requests-remaining") === "0") blockedUntil = nextUtcMidnight();

    const json = (await res.json()) as { errors?: unknown; response: T };
    const errs = json.errors && (Array.isArray(json.errors) ? json.errors.length : Object.keys(json.errors).length);
    if (errs) {
      console.error(`${label} errors:`, JSON.stringify(json.errors));
      const e = json.errors as Record<string, string>;
      if (e["requests"]) { blockedUntil = nextUtcMidnight(); return limit(); }
      if (e["rateLimit"]) { blockedUntil = Math.max(blockedUntil, Date.now() + 60_000); return limit(); }
      const stale = await lastGood();
      if (stale !== null) return stale;
      throw new Error(e["plan"] ? "Not included in the current API-Football plan." : "Live data provider rejected the request. Try again later.");
    }
    const clean = fixText(json.response) as T;
    const entry: CacheEntry = { at: Date.now(), ttl: ttlMs, data: clean };
    cache.set(url, entry);
    await writeDisk(url, entry);
    return clean;
  }
  return { call, limitedUntil, reset: () => { cache.clear(); blockedUntil = 0; } };
}

const scores = makeClient("https://v3.football.api-sports.io", () => {
  const key = process.env["API_FOOTBALL_KEY"];
  return key ? { "x-apisports-key": key } : null;
}, "Live football data");

const odds = makeClient("https://api-football-v1.p.rapidapi.com/v3", () => {
  const key = process.env["RAPIDAPI_KEY"];
  return key ? { "x-rapidapi-key": key, "x-rapidapi-host": "api-football-v1.p.rapidapi.com" } : null;
}, "Odds data");

export const apiFootball = scores.call;
/** Timestamp (ms) when live score updates resume, or null when not rate-limited. */
export const getLimitedUntil = scores.limitedUntil;
export const rapidOdds = odds.call;
export const getOddsLimitedUntil = odds.limitedUntil;

/** Test-only: clear caches and limit state. */
export const __resetFootballState = () => { scores.reset(); odds.reset(); };

// Some provider names arrive double-encoded (e.g. "LÃ¤hteenmÃ¤ki"); repair them.
function fixText(v: unknown): unknown {
  if (typeof v === "string") {
    if (!/[ÃÂ][\u0080-\u00ff]/.test(v)) return v;
    try { return new TextDecoder("utf-8", { fatal: true }).decode(Uint8Array.from(v, c => c.charCodeAt(0) & 0xff)); } catch { return v; }
  }
  if (Array.isArray(v)) return v.map(fixText);
  if (v && typeof v === "object") return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, fixText(x)]));
  return v;
}
