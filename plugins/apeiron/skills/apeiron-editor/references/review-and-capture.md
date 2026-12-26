# Verify changes and capture them

## Verify every write

Pair every mutation with the cheapest read that would catch a lie. `recipe ngine/03-verify-everything`
is the full discipline; the short version:

- After a scene edit → `scene.query` / `scene.inspect` for the field you set.
- After anything visual → a screenshot, and **look at it**.
- After a gameplay change → enter Play, `game.step` an exact number of ticks, then read state.
  `recipe gameplay/play-step-verify` covers deterministic play-testing.
- `qa.lint_scene` catches what screenshots miss — detached geometry, floating pieces, undescribed
  assets. Worth a call before declaring a build done.

A reply saying `[applied]` means a command dispatched. It does not mean the thing you wanted
happened.

**Searching for a value? Try the candidates in ONE call, do not iterate.** `ngine.try {variants,
measure}` runs each variant (a list of ops, the `ngine.batch` step shape) on the current scene, runs
your `measure` reads after each one, and rolls every variant back: no undo entry, the scene's hash
re-checked after each. The reply is one row per variant plus a comparison table (`pick:'.path'` on a
measure chooses the number a column shows). Then `ngine.try {variants, apply:<i>}` keeps the winner
as one undoable step. To SEE every variant, add `capture: {op:'scene.screenshot', args:{viewpoint,
path}}` (or `scene.screenshot_views`): the editor shoots each variant while it is applied, one file per
variant, and the reply waits for the last one. The person's view is paused and their clicks are dropped meanwhile
(the reply says how many), so keep the list short while someone works. They can press Stop or Escape: the reply then
says `stopped_by_person:true` and holds the variants that had finished. Ask before you run it again. Make the first variant `[]`, the scene as it is: it is
shot again at the end, and a table says per variant and view whether the picture CHANGED or the difference
is only noise, and which areas differ. Pin the exposure first (`render.set {auto_exposure:false, ev100}`): a live
meter answers each variant and falsifies the comparison. `scene.screenshot_views` gives every variant from several viewpoints in one grid.
To compare how the picture is DRAWN, give a variant its own capture arguments: `{label:'level 2', ops:[],
capture:{force_lod:2}}` beside `[]` shows whether a coarser mesh level can be seen from that viewpoint.

Three rules that cost sessions when missed (details in the references):

- **Read the driver's `driver: 127.0.0.1:<port> [<source>]` line.** An op sent to another agent's
  editor answers normally. With another agent on the machine, export `NGINE_MCP_PORT`.
- **Never move the shared camera for a plate.** Pass `viewpoint` to `scene.screenshot`.
- **`project.new` adopts the open scene.** Start from `project.start_empty` for an empty project.

## Effects move — judge them in time, and let the human watch

A screenshot of a fire or a particle effect is one sample of something that moves. Judge effects
with the time-aware tools, never from one frame:

- `vfx.capture {entity, times:[0.25, 1.0, 2.0], viewpoints:[{orbit_deg:0}, {orbit_deg:90}], isolate:true, background:"black", ev100:8}`
  restarts the effects at t = 0, advances them deterministically, and returns ONE labelled contact
  sheet (rows = time, columns = view) plus each cell's PNG. It borrows the camera and gives it back.
- `vfx.measure` — numbers over time: bounds (px and metres), centroid path, luminance in cd/m²,
  flicker frequency, loop seam, alive counts, GPU ms.
- `vfx.score {reference:"inbox:<file>", shot:"<cell.png>"}` — silhouette, colour and value against a
  reference, with hints naming the knob most likely responsible. `recipe authoring/vfx-from-reference`
  is the whole loop, including the exposure trap (judge a bright effect at a MANUAL `ev100`).
- `vfx.sweep` / `vfx.sensitivity` — N variants of one knob as one comparison plate.

The human sees what you are doing: Window ▸ Agents lists your session (one row, one colour — your
sub-agents share it) with the op you are running, and every entity you create or edit is outlined in
your colour with a name tag. If they turn on **Follow agent** (`ui.follow_agent {enabled:true}`), their
viewport glides to each viewpoint you capture from — so pass viewpoints instead of moving the shared
camera. **Undo is per conversation:** `edit.undo` reverts YOUR newest edit only, never the person's or
another agent's (and their Ctrl+Z skips yours); `agents.list` shows who else is attached and counts
collisions. If a call is refused with `conversation_stopped`, the person pressed Stop on you: stop
and tell them — do not reconnect.
