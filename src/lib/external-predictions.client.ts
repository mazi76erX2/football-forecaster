import type { ExternalPrediction } from "./external-predictions";

export type ExternalPredictionsResult = {
  rows: ExternalPrediction[];
  generatedAt: number | null;
  error: string | null;
};

export async function getExternalPredictions(home: string, away: string): Promise<ExternalPredictionsResult> {
  const query = new URLSearchParams({ home, away });
  const res = await fetch(`/api/external-predictions?${query}`);
  if (!res.ok) throw new Error(`Request failed (${res.status}).`);
  return (await res.json()) as ExternalPredictionsResult;
}
