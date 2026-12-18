import { NextResponse, type NextRequest } from "next/server";

import { getExternalPredictions } from "@/lib/external-predictions.server";

export async function GET(request: NextRequest) {
  const params = request.nextUrl.searchParams;
  const home = params.get("home")?.trim() ?? "";
  const away = params.get("away")?.trim() ?? "";
  if (!home || !away) {
    return NextResponse.json({ rows: [], generatedAt: null, error: "home and away are required." }, { status: 400 });
  }
  const data = await getExternalPredictions(home, away);
  return NextResponse.json({ ...data, error: data.generatedAt ? null : "No external predictions cached yet." });
}
