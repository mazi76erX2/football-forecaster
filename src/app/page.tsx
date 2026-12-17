import type { Metadata } from "next";

import HomeClient from "./home-client";

export const metadata: Metadata = {
  title: "Scoreline — Football predictions, odds & live scores",
  description:
    "Football match predictions, win/draw/loss chances, bookmaker odds comparison and value picks alongside live scores.",
  openGraph: {
    title: "Scoreline — Football predictions, odds & live scores",
    description: "A modern matchday dashboard for scores, fixtures and your favourite teams.",
    type: "website",
  },
};

export default function Page() {
  return <HomeClient />;
}
