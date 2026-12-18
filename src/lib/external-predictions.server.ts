import { readFile, stat } from "node:fs/promises";
import path from "node:path";

import { sameFixture, type ExternalPrediction } from "./external-predictions";

const FILE = process.env["EXTERNAL_PREDICTIONS_FILE"] ?? path.join(process.cwd(), "data", "external-predictions.json");

let cache: { at: number; rows: ExternalPrediction[] } | null = null;

async function load(): Promise<{ rows: ExternalPrediction[]; generatedAt: number | null }> {
  try {
    const info = await stat(FILE);
    if (cache && cache.at === info.mtimeMs) return { rows: cache.rows, generatedAt: info.mtimeMs };
    const rows = JSON.parse(await readFile(FILE, "utf8")) as ExternalPrediction[];
    cache = { at: info.mtimeMs, rows };
    return { rows, generatedAt: info.mtimeMs };
  } catch {
    return { rows: [], generatedAt: null };
  }
}

/** Cached third-party predictions for one fixture, matched by team names. */
export async function getExternalPredictions(home: string, away: string) {
  const { rows, generatedAt } = await load();
  return { rows: rows.filter((row) => sameFixture(row, home, away)), generatedAt };
}
