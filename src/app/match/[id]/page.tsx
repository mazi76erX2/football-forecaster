import type { Metadata } from "next";

import MatchClient from "./match-client";

export const metadata: Metadata = {
  title: "Match centre — Scoreline",
  description: "Live score, line-ups, table, head-to-head, predictions and stats.",
};

export default function MatchPage() {
  return <MatchClient />;
}
