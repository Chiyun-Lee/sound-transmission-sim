# Sound Transmission Sandbox

A small 2D sandbox for prototyping the **sound + fog-of-war** mechanic of a tactical
turn-based PVP CQB top-down shooter. You place an observer and a noise source on a
canvas, draw walls that dampen sound, and simulate how the noise reaches the observer —
producing a fuzzy **Perceived Source Cloud** that hints at where the noise came from
*without* revealing the exact source position or the wall geometry.

## The Perceived Source Cloud

The cloud is the core idea: it models the observer's **imperfect belief** about where a
noise originated — an auditory "tell", not ground truth. It is deliberately blurred and
biased so it acts as a *clue*, never a giveaway:

- It is pulled **inward** toward the source (each estimate sits a fraction `K` of the way
  back from the heard endpoint toward the source), so it brackets a region rather than
  marking a point.
- It is **smeared** by kernel density estimation, so it never traces wall edges or
  reveals the map's geometry.
- It only forms from sound the observer can actually **hear** (endpoints with clear
  line-of-sight), so walls shape it indirectly without being drawn into it.

## How a simulation works

1. **Emit.** A sunflower (phyllotaxis) disk of points is emitted from the source, filling
   a disk of the source's radius. A sound ray is projected to each point.
2. **Dampen.** Each wall a ray crosses subtracts a flat, per-thickness distance penalty
   (low / med / high), so rays behind thicker walls fall shorter. The endpoint is the
   ray's reduced reach.
3. **Hear.** The observer "hears" an endpoint only if it has clear line-of-sight to it
   (no wall in between). Heard endpoints are highlighted **yellow**, others faint grey.
4. **Estimate.** For each heard endpoint a **red** estimate dot is placed a fraction `K`
   of the way from the source toward that endpoint (default `K = 3/4`).
5. **Cloud.** A Gaussian KDE over the red dots is rendered as a translucent red
   **Perceived Source Cloud**, denser where estimates concentrate.

## Controls

- **Drag** the green **S** (source) and blue **O** (observer) to move them.
- Pick a thickness (low / med / high) and **click-drag** on empty canvas to draw a wall;
  line width reflects thickness.
- **Sliders:** ray density, source radius, per-thickness dampening (low/med/high), red-dot
  fraction `K`, cloud bandwidth, and cloud density threshold.
- **Simulate** runs the pipeline; **Refresh** clears walls and resets S/O to defaults.

## Running

```
pip install -r requirements.txt   # numpy + Pillow; tkinter ships with Python
python app.py
```

Tests: `python -m unittest discover -s tests`

## Layout

- `geometry.py` — pure simulation/geometry (sunflower emission, segment intersection,
  ray dampening + line-of-sight). No GUI, unit-tested.
- `app.py` — tkinter UI, red-dot placement, and the KDE Perceived Source Cloud.
- `tests/test_geometry.py` — unit tests for the geometry/physics.

---

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.