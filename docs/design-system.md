# Design system

**Idea:** a cube, the brand mark: three faces for skills, sales and decisions. It shows up as a
quiet lattice texture behind empty states and the upload area. Warm paper surfaces, deep teal
for action, a terracotta accent, and a saffron highlight used sparingly.

## Tokens (`frontend/src/app/globals.css`)

| Token | Light | Use |
|---|---|---|
| `--surface` | `#FBF8F2` | page |
| `--primary` | `#00695A` | actions, links, active navigation |
| `--accent` | `#B44A26` | secondary emphasis |
| `--highlight` | `#E0A526` | plan stage markers |
| `--good` / `--warn` / `--bad` | — | status only, always with text or an icon |

Dark mode is its own set of values (surface `#13201F`), not an automatic inversion.

## Type

- Body: IBM Plex Sans Arabic (Arabic and Latin in one family).
- Display headings: Reem Kufi.
- Numbers: IBM Plex Mono (`.num`), tabular, so figures line up in tables and KPI tiles.
- Arabic UI uses Latin digits (`ar-EG-u-nu-latn`), which most Egyptian business users expect in
  figures. In Arabic, every formatted number is wrapped in Unicode LTR isolates, so signs and `%`
  keep their order ("+4.5%", not "%4.5+").

## Charts

Two-series categorical palette, validated with the dataviz palette validator (all checks pass):

| Mode | Series 1 | Series 2 | Surface | Worst CVD ΔE | Normal ΔE |
|---|---|---|---|---|---|
| Light | `#008C76` | `#C4532D` | `#FBF8F2` | 11.0 (deutan) | 24.4 |
| Dark | `#1FA090` | `#DD7048` | `#13201F` | 10.4 (protan) | 24.2 |

Rules followed in `components/charts.tsx`:

- bars at most 24 px wide with a 4 px rounded end;
- 2 px lines and one y-axis;
- incomplete periods drawn faded and labelled;
- a legend whenever there are two or more series;
- hover and keyboard tooltips;
- a "show as table" view on every chart;
- charts measure their container, so text keeps its pixel size on phones.

## Layout and direction

- Logical properties only (`ms-`, `ps-`, `start`, `end`), so the same markup works RTL and LTR.
- Charts are drawn LTR, since time runs left to right; text around them follows the page direction.
- Visible focus rings, a skip link, labelled form fields, and `role="alert"` for errors.
- No browser dialogs: destructive actions use an inline two-step confirmation that shows the error if the action fails.
