"""Research-only collector: open prediction sites in real Chrome and save the HTML.

The sites sit behind Cloudflare, so a plain HTTP client gets a 403 challenge page.
This drives your installed Chrome through Playwright with its own persistent profile,
the same pattern as ~/Documents/linkedin-feed-watcher. If a challenge needs a human,
finish it in the Chrome window; the script waits and then saves the page.

Setup:
    python3 -m venv .venv && source .venv/bin/activate
    pip install playwright
    python collect.py

Usage:
    python collect.py                       # default sites
    python collect.py forebet=https://www.forebet.com/en/football-predictions
    python collect.py --profile ~/.cache/my-chrome --out pages

Then parse with:
    bun research/prediction-sources/parse.ts pages/*.html --out parsed.json
"""
import argparse
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

DEFAULT_SITES = {
    "forebet": "https://www.forebet.com/en/football-predictions",
    "predictz": "https://www.predictz.com/predictions/",
    "windrawwin": "https://www.windrawwin.com/tips/england-premier-league/",
}

CHALLENGE = re.compile(r"Just a moment|Attention Required|Verify you are human|Checking your browser", re.I)


def wait_for_page(page, timeout_s: int = 45) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if not CHALLENGE.search(page.title()):
            return
        page.wait_for_timeout(1000)
    print("\n  Still on a Cloudflare challenge. Finish it in the Chrome window; waiting up to 5 more minutes...")
    deadline = time.time() + 300
    while time.time() < deadline:
        if not CHALLENGE.search(page.title()):
            return
        page.wait_for_timeout(2000)
    raise SystemExit(f"  Challenge not cleared for {page.url}. Run again once Chrome can open it.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("sites", nargs="*", help="name=url (defaults cover the three sources)")
    ap.add_argument("--profile", default=str(Path.home() / ".cache" / "scoreline-research" / "chrome-profile"))
    ap.add_argument("--out", default=str(Path(__file__).parent / "pages"))
    ap.add_argument("--pause", type=float, default=4.0, help="seconds between sites")
    args = ap.parse_args()

    sites = dict(DEFAULT_SITES)
    for raw in args.sites:
        name, _, url = raw.partition("=")
        if not url:
            sys.exit(f"expected name=url, got {raw!r}")
        sites[name] = url

    out = Path(args.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    profile = Path(args.profile).expanduser()
    profile.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(profile),
            channel="chrome",
            headless=False,
            viewport={"width": 1440, "height": 900},
            args=["--no-first-run", "--no-default-browser-check"],
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        for i, (name, url) in enumerate(sites.items()):
            if i:
                page.wait_for_timeout(int(args.pause * 1000))
            print(f"== {name}: {url}")
            page.goto(url, wait_until="domcontentloaded", timeout=90_000)
            wait_for_page(page)
            page.wait_for_timeout(1500)
            target = out / f"{name}.html"
            target.write_text(page.content(), encoding="utf-8")
            print(f"   saved {target} ({target.stat().st_size} bytes, title: {page.title()!r})")
        ctx.close()
    print("\nNow run: bun research/prediction-sources/parse.ts pages/*.html --out parsed.json")


if __name__ == "__main__":
    main()
