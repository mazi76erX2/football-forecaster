import { PauseCircle } from "lucide-react";

/** Formats a timestamp in the visitor's local time zone (overridable for tests). */
export const formatLocalTime = (ms: number, timeZone?: string, locale: string | string[] = []) =>
  new Date(ms).toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit", ...(timeZone ? { timeZone } : {}) });
const fmt = (ms: number) => formatLocalTime(ms);

/** Shown when the live-data provider's request limit is reached. */
export function LimitBanner({ resumesAt, lastUpdated }: { resumesAt: number; lastUpdated?: number | undefined }) {
  const minuteLimit = resumesAt - Date.now() < 5 * 60_000;
  return (
    <div className="limit-banner" role="status">
      <PauseCircle size={18} />
      <div>
        <strong>Live updates paused</strong>
        <span>
          {minuteLimit ? "Too many requests in a short time." : "The daily live-data limit has been reached."}
          {lastUpdated ? ` Showing scores last updated at ${fmt(lastUpdated)}.` : ""} Updates resume at {fmt(resumesAt)}{minuteLimit ? "" : " (midnight UTC)"}.
        </span>
      </div>
    </div>
  );
}

/** Refetch timing that waits for the limit to reset instead of hammering the provider. */
export const pausedInterval = (limitedUntil: number | null | undefined) =>
  limitedUntil && limitedUntil > Date.now() ? Math.max(30_000, Math.min(limitedUntil - Date.now() + 5_000, 2 ** 31 - 1)) : null;
