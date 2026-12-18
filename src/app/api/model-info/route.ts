import { readFile } from "node:fs/promises";
import path from "node:path";

import { NextResponse } from "next/server";

/** Provenance for the prediction card: metrics written by ml/train.py. */
export async function GET() {
  try {
    const raw = await readFile(path.join(process.cwd(), "ml", "models", "metrics.json"), "utf8");
    const metrics = JSON.parse(raw) as { trained_at: string; rows: Record<string, number>; test: Record<string, unknown> };
    return NextResponse.json({ trainedAt: metrics.trained_at, rows: metrics.rows, test: metrics.test });
  } catch {
    return NextResponse.json({ error: "Model metrics are not available." }, { status: 404 });
  }
}
