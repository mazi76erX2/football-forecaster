# DESIGN.md: Scoreline token contract

Read this before every component. Mode: **Operate** (a matchday dashboard used in a
hurry), so precision and scanability outrank expression. One contract for every
screen: home, match centre and the detail panel. No drift.

Component source: shadcn/ui primitives stay in `src/components/ui/`. Free Loopo
components from [Ingot UI](https://ingotui.com) are adapted under
`src/components/ingot/` and re-skinned with the tokens below; the CLI's registry
entries are copied by hand because `ingotui add` currently fails on them.

## 01 palette roles

| Token | Value | Role | Reason |
|---|---|---|---|
| `--background` | `oklch(.982 .006 95)` | page ground | warm paper, glare-free for long sessions |
| `--card` | `oklch(1 0 0)` | panels, rows, popovers | one step above ground separates work areas |
| `--surface` | `oklch(.96 .005 90)` | hover and recessed strips | only where content is being read closely |
| `--foreground` | `oklch(.19 .02 220)` | primary text | 14:1 on ground |
| `--muted-foreground` | `oklch(.54 .018 225)` | secondary text, captions | 6.2:1 on ground, still quieter |
| `--inverse` | `oklch(.19 .02 220)` | top bar, feature blocks, active pills | the one dark mass; identity anchor |
| `--inverse-foreground` | `oklch(.96 .004 90)` | text on inverse | 14:1 on inverse |
| `--brand` | `oklch(.64 .18 35)` | signal accent, active tab, links | warm matchday red-orange |
| `--brand-soft` | `oklch(.96 .025 36)` | selected rows, value picks | accent tint, never a gradient |
| `--live` | `oklch(.59 .19 27)` | live score and status text | semantic state only |
| `--border` | `oklch(.89 .008 90)` | hairlines | structure without boxes |
| `--ring` | `oklch(.64 .18 35)` | focus ring | always visible, never color alone |

State colors (live, finished, upcoming) are text plus a label, never color alone.

## 02 font pairing

- Sans: **DM Sans**, stack `"DM Sans", system-ui, -apple-system, "Segoe UI", sans-serif`.
  Reason: neutral grotesque with a friendly roundness that matches the paper ground.
- Display and numerals: **Space Grotesk**, stack `"Space Grotesk", "DM Sans", sans-serif`.
  Reason: scores, kick-off times and stat numbers are measurement data; its
  tabular figures keep columns from dancing between renders.
- No serif anywhere. One sans, one display face, nothing else.
- Every number that aligns in a column (scores, odds, table stats, dates) gets
  `font-variant-numeric: tabular-nums`.

## 03 type ramp

| Step | Size/line | Weight | Use |
|---|---|---|---|
| Caption | 11/1.4 | 600 | status chips, league counts, footnotes |
| Small | 12/1.45 | 500 | team meta, timestamps, side counts |
| UI | 13/1.45 | 600 | buttons, filters, nav, inputs |
| Body | 14/1.6 | 400 | paragraphs, notes, table cells |
| Emphasis | 16/1.35 | 700 | match teams, card titles |
| Section | 20/1.2 | 700 | panel headings |
| Title | 26/1.1 | 800 | toolbar and page section titles |
| Page | 34/1.08 | 800 | the one h1 per screen |
| Hero | clamp(34px, 3vw, 44px)/1.08 | 800 | home heading only |

No text below 11px. Tracking stays at 0 except the h1 at -0.02em. No all-caps
eyebrow above a heading; a label that matters becomes the heading itself.

## 04 4px spacing grid

Scale: `4, 8, 12, 16, 24, 32, 48`. Tight groups inside a component (icon to label,
chip to count) use 4 or 8. Separation between groups uses 16 or 24. Page gutter is
16 mobile and 36 desktop. Row padding is 12 vertical / 16 horizontal; card padding
is 20. More space above a heading than below it. Hit targets: 44px mobile, 24px
desktop minimum.

## 05 radius hierarchy

Base `--radius: 6px`. Concentric: outer radius = inner radius + padding.
- Panels and league groups: `10px` outer with `6px` inner controls at a 4px gap.
- Match rows and inner surfaces: `6px`.
- Pills (`999px`) only for status tags and the prediction tag; everything else is
  `6px`. Avatars and team marks are `50%`.

## 06 motion curve

One authored curve: `cubic-bezier(.22, 1, .36, 1)` (exponential ease-out).
- State change: `180ms`; press: `90ms` with `scale(.97)`.
- Animate named properties only (`background-color`, `color`, `border-color`,
  `opacity`, `transform`). Never `transition: all`.
- Entrances start from an already-visible default; no enter animation on load.
- Everything collapses to no motion under `prefers-reduced-motion: reduce`.

## Gate

Any hit fails the gate and the draft is reworked: eyebrow text above a heading,
pulse dots, glowing text, purple gradients, three identical feature cards, a fake
hero dashboard, emojis, icon spam, serif mixed with sans, decorative section
separators, walls of text, `01 /` section labels, the Ink/Paper/Ember palette
cliché, and fake names in testimonials.
