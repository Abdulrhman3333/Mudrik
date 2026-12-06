# Renderer decisions (3.2, 3.5)

Owner: Rawan (M2). The interfaces are preliminary; these notes record the decisions the current
renderer makes so the final design can keep or replace them knowingly. No App Spec change is involved.

## Text colour in dark mode
The App Spec theme (`backend/schemas.py` `Theme`: mode, primary, background, radius, font, nav,
density) has no text-colour token, so the renderer derives it (`frontend/src/lib/theme.ts`).

- Dark mode: `#F2F2F2`. Light mode: `#1D2923`. Both are the neutral colours the renderer already used.
- Default backgrounds when `theme.background` is missing: dark `#111111`, light `#F6F6F2`.
- If the spec's background would make the preferred colour hard to read (for example `mode: dark`
  with a light `background`), the renderer uses the other colour: the one with the higher WCAG
  contrast ratio against the background.
- Buttons and the banner keep white text on `theme.primary`.

Measured contrast ratios (WCAG 2.x formula, `frontend/tests/theme.test.ts`):

| Text | Background | Ratio | WCAG AA body text needs |
|---|---|---|---|
| `#F2F2F2` | `#111111` (dark default) | 16.9 | 4.5 |
| `#1D2923` | `#F6F6F2` (light default) | 13.9 | 4.5 |
| white | `#416A51` (fixture primary) | 6.2 | 4.5 |

Why not add a `text` token: it would be a schema change (lead approval and regeneration) for a value
the renderer can compute. If the team later wants studios to pick a text colour, that is the change to
propose.

## Font
Noto Sans Arabic through `next/font` (`frontend/src/app/layout.tsx`). It is downloaded at build time
and served from our own origin, so the running app makes no request to Google. `theme.font` picks a
stack (`default`, `rounded`, `serif`; unknown values use `default`), each ending in system fonts.

## Direction and bidi
- `dir` comes from `meta.direction`; the language toggle switches `dir` and `lang` together.
- Ids and prices inside a sentence of the other direction are wrapped in `<bdi>` (for example the
  order line `طلب تجريبي <bdi>demo-1</bdi> · <bdi>36 ريال</bdi>`), so Latin ids and numbers keep their
  place in Arabic text.
- Platform text outside the phone (headings, labels, status lines) uses `unicode-bidi: plaintext`, so
  each line takes its direction from its own first strong character.

## English toggle: what it covers
Shown only when the spec is bilingual. It switches renderer labels, runtime messages (login, cart,
payment, order status) and mock pack names and prices. Component text written in the spec
(`props.text`, `props.label`) is shown as written: the spec has one text per component, and translating
it would mean inventing content.

## Toasts
Runtime results (wrong OTP, added to cart, payment) appear as a toast for 2.5 s, in the current
language. The toast never takes taps (`pointer-events: none`), the screen gets bottom padding while it
shows so it covers nothing, and switching language clears a toast written in the old language.

## Static map
`frontend/public/mock/static-map.svg`: drawn by hand, no real streets, places or location data, and
no map service is called.

## Evidence
`frontend/tests/theme.test.ts` (contrast), `frontend/tests/e2e/renderer.e2e.mjs`,
`components.e2e.mjs`, `order.e2e.mjs` (bidi id, toast never blocks, toast cleared on toggle) and
`edit.e2e.mjs` (platform status line uses `unicode-bidi: plaintext`). Results: `docs/eval_report.md`.
