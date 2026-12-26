# Conventions that bite, and how to take a clean plate

`recipe ngine/04-conventions` is the full table, fenced against the code and always in sync with
the build you are running. These are the entries that cost the most time.

## Arguments and identity

- **Unknown argument keys are hard errors.** There is one name per argument and
  no synonym is accepted; `describe <op>` is the per-op truth.
- **Entity ids like `e5v0` are ephemeral.** They renumber across save/load and churn on undo.
  Address anything durable **by name**, and re-query ids after any reload.

## Units and space

- **Colours are LINEAR RGB**, not sRGB. An sRGB 0.5 mid-grey is ~0.22 linear.
- **Ground coordinates are XZ**, Y is up.
- **There is no global degrees-vs-radians rule.** Degrees for `env.set_time` and
  `scene.set_transform` rotation; radians for `spline.set_point {roll}`. Check `describe <op>`.
- **Primitive sizes are not uniform.** `plane` is 2×2 m; the others are 1×1×1. `place.catalog`
  prints each kind's real bounds — read it instead of placing one to measure.

## Clean captures

Before any screenshot meant for judging a scene:

```bash
python scripts/driver.py call ui.overlays '{"preset":"clean"}'
python scripts/driver.py call scene.select '{"mode":"replace","entities":[]}'
python scripts/driver.py call env.set_time '{"hours":13,"day_length_sec":0}'
```

The clock reply uses `hours`. To verify a group field edit, call
`scene.get_component_field` with the same entity selectors and check each result row.
Use `material.query {asset}` to inspect a material directly by ID, including IDs returned
by `scene.raycast`. Use `geometric_normal` for alignment, `shading_normal` for
smooth reflection direction, and `max_distance` with `any_hit:true` for a bounded occlusion test.

`day_length_sec:0` pins the sun. Without it the sun drifts between captures and any A/B
comparison is void. Restore chrome with `ui.overlays '{"preset":"default"}'`.

Under clouds that is not enough: wind keeps moving them with the clock stopped, and each change
restarts the indirect lighting. Hold it with `wind.set {speed:0}` (saved with the scene) or
`game.clock {paused:true}` (the whole world, not saved), then wait the frames the capture's message
prints, about 4,200 (70 s at 60 fps) after a jump of the hour in a large level.

Captures are **settled** by default: after a cook, an import, a texture-graph apply or a light /
post / exposure edit they wait (bounded) for the work and for exposure and GI to converge, then
LEAD their reply with `settled:true after N s (waited for, …)` or `settled:false — this frame is
NOT settled` plus what is pending, and the exposure the frame was taken at. Read that line before
re-shooting or polling a cook; `settle:false` opts out. When no frame rendered after the request
came back at all, the capture refuses with `precondition.stale_frame`.

**Output paths are confined.** An op that writes a file (`path`, `out_dir`, …) writes only inside
the open project, the projects workspace, the capture folder or the OS temp folder. A RELATIVE path
lands in the capture folder (`<project>/Saved/Captures/`), not your working directory — the reply
names the real path. Anything else is refused naming `NGINE_MCP_WRITE_ROOTS` (`;`-separated extra
roots, set at launch) for a pipeline that genuinely writes elsewhere. A capture op refuses such a
path at once, before it waits for a frame.

### A plate that must be reproducible: pass the viewpoint

`camera.set` writes the **shared** viewport camera, and anyone else looking at the editor — another
agent, or a human at the mouse — shares it. A plate framed that way can be stolen between the
`camera.set` and the capture, and nothing in either reply says so: you get a normal-looking
screenshot of the wrong thing.

Pass the viewpoint to the capture instead. It renders in your OWN render view at that pose
(`view:"own"` is implied), so there is no window to lose and the person's viewport never moves:

```bash
python scripts/driver.py call scene.screenshot '{
  "path":"plate.png",
  "viewpoint":{"position":[-0.6,1.2,0.9],"target":[-0.2,1.0,0.4],"fov":40},
  "width":1100,"height":900,"overlays":"clean"}'
```

The fields are `position` / `target` / `fov` / `roll` (not `eye` / `look`), or `{entity}` alone to look
through a camera or any entity. For an orthographic plate (a plan view, an elevation, a map overlay)
pass `"projection":"ortho","ortho_height":H` (the frame's full height in metres) instead of `fov`. Pinning `width`+`height` makes the size hold regardless of the dock
layout, which is what makes two plates comparable at all.

**Settled A/Bs live in your own view too.** Your view keeps its own temporal state (TAA, GI history,
exposure), so a look A/B with GI on or a GPU timing settles there (`settle {taa_frames}`) while the
person keeps working. Never present your camera in the person's viewport for a measurement — ops
whose description says CHANGES THE PERSON'S VIEW are for when the person asked to be shown something.

`python scripts/driver.py measure` locks the camera and pins capture size, overlays, exposure and clock in one step for
a comparable series (the sun is pinned where it is, or at `--hours`); `measure --off` releases it and puts the
scene's own clock and exposure back.

The same op takes `isolate` + `background`, and that pair is the **control plate** for any "is the
asset broken or is the renderer broken?" question: render the subject alone, at its bind/rest state,
on a flat backdrop. A defect that survives isolation is in the geometry; one that vanishes was
lighting, shadowing, or a neighbouring object.

The two capture ops take different size arguments because they capture different things.
`shot` renders an **offscreen** target and pins width+height, so two plates are directly
comparable. `shot --ui` captures the live **OS window**: it takes `width` alone (aspect comes from
the window) and will not upscale past the current window size. Want a bigger `--ui` source?
Enlarge the window.
