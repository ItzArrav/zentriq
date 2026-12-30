# Zentriq design system

Direction: exact, dry, quietly industrial. Warm paper evidence sheets on the
marketing site, a graphite instrument console in the app. Lime `#E4F87A` is
the one accent and is spent sparingly: logo mark, selection progress, primary
actions. Everything else is neutral; semantic colour (pass/fail/blocked) is
the only other hue and it always means something.

## Tokens

Marketing pages (`tailwind.site.config.js`, `site.css`):

| Token | Value | Role |
| --- | --- | --- |
| ink | `#171717` | text and primary buttons |
| muted / faint | `#525252` / `#737373` | secondary / meta text |
| line | `#E5E5E5` | hairline borders |
| wash | `#FAFAF9` | raised hover surface |
| mark | `#E4F87A` | accent, used rarely |
| paper | `#F4F1E8` | landing hero sheet |

Console (`index.html` `:root`): `--zq-panel`, `--zq-panel-2`, `--zq-line`,
`--zq-text`, `--zq-muted`, `--zq-faint`, `--zq-accent` (lime on dark, deep
green `#3f6212` on light for contrast), `--zq-pass/fail/warn` with soft
tints. Light theme redefines the same names under `html.light`.

Type: Geist for the interface, Geist Mono for run ids, figures and meta.
Weights 400 and 500 only; hierarchy comes from size and colour, not weight.
Sentence case everywhere; no tracked capitals. Numbers use tabular figures.

## Rules

- 4px spacing grid; sidebar rows 36px with a fixed 24px icon column.
- Borders are hairlines (the text colour at low opacity, e.g. `--zq-line`).
  Depth on dark comes from surface steps, not shadows or glows.
- Radii nest: outer radius minus padding equals inner radius (controls 8,
  cards 12, panels 12-14, phone shell 34/26 screen).
- One animated moment per surface, eased `cubic-bezier(0.22, 1, 0.36, 1)`;
  all animation stops under `prefers-reduced-motion`.
- Every interactive element has a visible `:focus-visible` ring.
- Status is a word in one aligned column, never a glowing pill. Counts and
  meta are quiet mono text.
- Product truth over decoration: hero and demo show captured runs and real
  screenshots. The one interactive flourish is the Hairline terminal figure
  (`static/hairline-terminal.js`, MIT, Lucas Marques) in the landing CTA.

## Waivers

- Colour and font literals remain in the prebuilt Tailwind sheets and the
  per-page `<style>` blocks (the token source of truth is the Tailwind
  config plus the `--zq-*` custom properties). Migrating every literal into
  `:root` is tracked future work, not a redesign gate.
- Mono is the lab-report material of this product, so run metadata stays in
  Geist Mono (not a generic tracked-capital eyebrow).
- The em dash in `<title>Zentriq — …</title>` is the brand lockup.
- Mono meta joins fields with middle dots (`TC-001 · P0 · 1.9s`) and service
  lists are numbered `01–08`: both are the lab-report material of the product,
  kept consistent everywhere rather than mixed with commas elsewhere.
