import { NextResponse, type NextRequest } from "next/server";

import { getPredictions } from "@/lib/predictions.functions";

export async function GET(request: NextRequest) {
  try {
    const ids = (request.nextUrl.searchParams.get("ids") ?? "")
      .split(",")
      .filter(Boolean)
      .map(Number);
    const data = await getPredictions({ data: { ids } });
    return NextResponse.json(data);
  } catch {
    return NextResponse.json({ error: "Invalid request." }, { status: 400 });
  }
}
