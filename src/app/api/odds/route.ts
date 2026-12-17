import { NextResponse, type NextRequest } from "next/server";

import { getOdds } from "@/lib/predictions.functions";

export async function GET(request: NextRequest) {
  try {
    const data = await getOdds({ data: Object.fromEntries(request.nextUrl.searchParams) });
    return NextResponse.json(data);
  } catch {
    return NextResponse.json({ error: "Invalid request." }, { status: 400 });
  }
}
