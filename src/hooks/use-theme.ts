"use client";

import { useEffect, useState } from "react";

export type Theme = "system" | "light" | "dark";

const KEY = "scoreline-theme";

const systemDark = () => typeof window !== "undefined" && window.matchMedia("(prefers-color-scheme: dark)").matches;

/** Appearance preference: system by default, persisted when overridden. */
export function useTheme() {
  const [theme, setThemeState] = useState<Theme>("system");
  const [dark, setDark] = useState(false);

  useEffect(() => {
    const stored = (localStorage.getItem(KEY) as Theme | null) ?? "system";
    setThemeState(stored);
    setDark(stored === "dark" || (stored === "system" && systemDark()));
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => {
      const current = (localStorage.getItem(KEY) as Theme | null) ?? "system";
      if (current === "system") setDark(media.matches);
    };
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  const setTheme = (next: Theme) => {
    setThemeState(next);
    localStorage.setItem(KEY, next);
    setDark(next === "dark" || (next === "system" && systemDark()));
  };

  return { theme, setTheme, dark };
}
