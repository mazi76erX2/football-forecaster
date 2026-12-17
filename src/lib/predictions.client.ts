import type { getOdds as serverOdds, getPredictions as serverPredictions } from "./predictions.functions";

export type PredictionsResult = Awaited<ReturnType<typeof serverPredictions>>;
export type OddsResult = Awaited<ReturnType<typeof serverOdds>>;

async function getJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Request failed (${res.status}).`);
  return (await res.json()) as T;
}

export const getPredictions = (input: { data: { ids: number[] } }) =>
  getJson<PredictionsResult>(`/api/predictions?ids=${input.data.ids.join(",")}`);

export const getOdds = (input: { data: { id: number } }) =>
  getJson<OddsResult>(`/api/odds?id=${input.data.id}`);
