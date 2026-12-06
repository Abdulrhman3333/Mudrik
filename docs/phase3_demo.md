# Phase 3 in the presentation and the live demo (Rawan, M2)

Rawan's part of 7.3/7.4, for the team to fit into `docs/presentation.md` and `docs/demo_script.md`
(those two files are shared; this one does not edit them). Only measured numbers are used; their
source is `docs/eval_report.md`.

## Slide: "From chat to a clickable app" (Solution section, about 40 seconds)
**On the slide**
- Left: one chat bubble ("أبغى تطبيق لمقهى…"). Middle: a small JSON block labelled *App Spec*.
  Right: the phone prototype.
- One line: *The LLM writes only the spec. Fixed components draw it. Nothing is generated as code.*
- Small footer: *Every edit is a new version. Undo never loses anything.*

**Speaker script**
> The client describes the app in their own words. The model fills in one thing only: a structured
> spec, checked against the studio's catalog. If the spec isn't valid, it's rejected. It's never
> half-applied.
> Our renderer draws that spec with 19 fixed components, right to left, in the studio's colours.
> Login, cart, payment and order tracking all work, but they're simulated: no real data and no real
> payment.

## Slide: "Small edits, safely" (Results section, about 30 seconds)
**On the slide**
- *100 scripted edits: 100 applied correctly, all under 3 s (median 14 ms over HTTP).*
- *A change can only touch the selected component.*
- One small table: cosmetic 50/50, content 40/40, structural 10/10.

**Speaker script**
> When the client taps a button and says "make it green", only that button's properties can change.
> We checked this with 100 scripted edits. All 100 were applied correctly, each under 3 seconds, and
> each one was labelled and could be undone.
> To be clear: these use reference patches. How well the model understands the request is measured
> separately, and that number comes from the gold-scenario replay.

Fill in the LLM numbers only after `scripts/replay_gold.py` has run with a provider. Until then, the
slide shows only the edit numbers.

## Live demo: Rawan's segment (about 70 seconds of the 3 minutes)
It starts right after the prototype first appears.
1. **Click through** (20 s): menu → product → add to cart → cart → checkout → demo payment → order
   status. Say: "Everything here is simulated; the payment is labelled *demo*."
2. **Small edit** (25 s): turn on *Edit mode*, tap the primary button, change its colour or text →
   *Apply edit*. The phone updates at once. Point to the version list: "version 2, labelled cosmetic".
3. **Undo** (15 s): press *Undo*. The button goes back, and a new version appears. Say: "Undo
   doesn't erase. It adds a version."
4. **Hand over** to the feature-impact and send/lock segment.

Slow down when each change lands, so the audience sees it (7.4 tip).

## Backup plan
| Problem | What to do |
|---|---|
| LLM slow, down, or no key | Use *Create fixture session*. It loads the hand-written coffee spec and says so. Steps 1–3 above need no LLM. |
| Backend down | The prototype's click-through still works with the backend stopped (tested: `order.e2e.mjs`). Edits and undo need the backend. |
| Laptop or network fails | Play the backup video (the team records it in 7.3). |

## Before going on stage
- `npm run build && npm run start` in `frontend/`; `python -m uvicorn backend.main:app` from the root.
- Run `npm run test:e2e -- renderer components edit chat`, then stop the backend and run
  `npm run test:e2e -- order`. Start the backend again.
- Create a fresh fixture session so the version list starts at v1.

## Q&A for Phase 3
- **Why not let the LLM build the app?** It writes a spec that we validate. Fixed components draw it,
  so nothing it writes can break the prototype or run as code.
- **What if the model returns something invalid?** Pydantic rejects it. There is one retry with the
  error, and then a clear failure. The session never changes on a bad answer.
- **Can an edit break other screens?** No. The patch may touch only the selected component's
  allowed props, and the result is checked again before it is saved.
- **Is the payment or the map real?** No. Both are labelled demo. The map is a hand-drawn image, and
  no map or payment service is called.
- **How fast are edits?** Measured on 100 scripted edits: median 14 ms and maximum 111 ms over HTTP,
  without the model. With the model, the number comes from the provider run. Don't quote one until it
  exists.
- **Does it work in English?** Yes, for bilingual specs. The toggle switches the runtime messages
  and the mock data. Spec text is shown as the studio wrote it.
