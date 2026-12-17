import { NextResponse, type NextRequest } from "next/server";

import { getFixturesByDate } from "@/lib/football.functions";

export async function GET(request: NextRequest) {
  try {
    const data = await getFixturesByDate({ data: Object.fromEntries(request.nextUrl.searchParams) });
    return NextResponse.json(data);
  } catch {
    return NextResponse.json({ error: "Invalid request." }, { status: 400 });
  }
}
