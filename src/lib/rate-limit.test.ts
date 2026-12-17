import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiFootball, getLimitedUntil, nextUtcMidnight, QuotaError, __resetFootballState } from "./football.server";
import { resolveMatch } from "./match-fallback";
import { formatLocalTime, pausedInterval } from "@/components/LimitBanner";

const NOW = Date.UTC(2026, 8, 29, 19, 0, 0);
const json = (body: unknown, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), { status: 200, headers: { "content-type": "application/json", ...headers } });

describe("daily-limit response", () => {
  beforeEach(() => {
    vi.useFakeTimers(); vi.setSystemTime(NOW);
    process.env["API_FOOTBALL_KEY"] = "test";
    __resetFootballState();
    vi.spyOn(console, "error").mockImplementation(() => {});
  });
  afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); });

  it("throws QuotaError resuming at next UTC midnight when requests are exhausted", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json({ errors: { requests: "limit reached" }, response: [] })));
    const err = await apiFootball("/fixtures", { date: "2026-09-29" }, 60_000).catch(e => e);
    expect(err).toBeInstanceOf(QuotaError);
    expect(err.resumesAt).toBe(Date.UTC(2026, 8, 30, 0, 0, 30));
    expect(getLimitedUntil()).toBe(err.resumesAt);
  });

  it("stops calling the provider while blocked", async () => {
    const f = vi.fn(async () => json({ response: [1] }, { "x-ratelimit-requests-remaining": "0" }));
    vi.stubGlobal("fetch", f);
    expect(await apiFootball("/a", {}, 0)).toEqual([1]);
    await expect(apiFootball("/b", {}, 0)).rejects.toBeInstanceOf(QuotaError);
    expect(f).toHaveBeenCalledTimes(1);
  });

  it("serves cached data instead of failing when limited", async () => {
    vi.stubGlobal("fetch", vi.fn()
      .mockResolvedValueOnce(json({ response: ["cached"] }))
      .mockResolvedValueOnce(json({ errors: { requests: "x" }, response: [] })));
    await apiFootball("/fixtures", { live: "all" }, 1_000);
    vi.setSystemTime(NOW + 5_000); // cache expired
    expect(await apiFootball("/fixtures", { live: "all" }, 1_000)).toEqual(["cached"]);
    expect(getLimitedUntil()).not.toBeNull();
  });

  it("blocks only ~60s on a 429 burst", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("", { status: 429 })));
    const err = await apiFootball("/x", {}, 0).catch(e => e);
    expect(err.resumesAt).toBe(NOW + 60_000);
  });
});

describe("cached match fallback", () => {
  it("returns last good match with the new resume time when rate-limited", () => {
    const store = new Map();
    resolveMatch(store, "1", { match: { id: 1, score: "1-0" } }, 100);
    const r = resolveMatch(store, "1", { match: null, limitedUntil: 9_999 }, 200);
    expect(r.match).toEqual({ id: 1, score: "1-0" });
    expect(r.limitedUntil).toBe(9_999);
    expect(r.savedAt).toBe(100);
  });

  it("does not use stale data when not rate-limited, or for other matches", () => {
    const store = new Map();
    resolveMatch(store, "1", { match: { id: 1 } }, 100);
    expect(resolveMatch(store, "1", { match: null, limitedUntil: null }, 200).match).toBeNull();
    expect(resolveMatch(store, "2", { match: null, limitedUntil: 9_999 }, 200).match).toBeNull();
  });
});

describe("local-time resume calculation", () => {
  const resume = nextUtcMidnight(NOW);
  it("resumes just after the next UTC midnight", () => {
    expect(new Date(resume).toISOString()).toBe("2026-09-30T00:00:30.000Z");
    expect(nextUtcMidnight(Date.UTC(2026, 8, 29, 23, 59))).toBe(resume);
  });
  it("shows the resume time in the visitor's time zone", () => {
    expect(formatLocalTime(resume, "UTC", "en-GB")).toBe("00:00");
    expect(formatLocalTime(resume, "America/New_York", "en-GB")).toBe("20:00");
    expect(formatLocalTime(resume, "Asia/Tokyo", "en-GB")).toBe("09:00");
    expect(formatLocalTime(resume, "Asia/Kolkata", "en-GB")).toBe("05:30");
  });
  it("waits until the limit resets before refetching", () => {
    vi.useFakeTimers(); vi.setSystemTime(NOW);
    expect(pausedInterval(null)).toBeNull();
    expect(pausedInterval(NOW - 1)).toBeNull();
    expect(pausedInterval(NOW + 1_000)).toBe(30_000);
    expect(pausedInterval(resume)).toBe(resume - NOW + 5_000);
    vi.useRealTimers();
  });
});
