# Test your module and spawn entities

## Test it

```bash
cargo test        # in Modules/my-game, after one ngine module-build: your plain functions, natively
```

Keep a rule's arithmetic in plain functions over your declared structs and test those; a system is
the thin part that reads the tick and calls them. To drive a SYSTEM, use the test double
`apeiron_sdk::testing` (dev-dependency feature `testing`, the template's tests show it):
`MockHost::install()` records every verb call, log and spawn and answers what you program
(`host.answer("has_tag", |c| MockAnswer::Bool(true))`, a record read with
`host.answer("raycast", |c| MockAnswer::record(RayHit { distance: 3.0, ..Default::default() }))`,
`MockAnswer::Refuse { code, message }`; an answer of another kind than the verb returns fails the test), and
`TickBuilder::new(&[e]).transforms(&[t]).writes::<Transform>().event(EventKind::BeginOverlap, e, "", &[..]).run(my_system)`
returns its result and writes (`out.transform(e)`); `.optional(rows)` and `.view("trees", rows)` give it the
system's `optional` components and views, each `rows` a `TickBuilder` of its own. With no double a verb answers `Error::NoHost`. A
verb with declared state runs in a test on the input the engine would send:
`apeiron_sdk::verb::encode_call_with_state(tick, dt, target, &args, &VerbState::new(&[e]).component(&[v]).writes::<C>())`,
then `run_verb_bytes` and `reply_writes` show what it wrote (the shooter sample's `shooter-items` tests do).
Then in the editor: `build.run {module}` → `game.play` → `game.pause` → `game.step {ticks:60}`, and
`scene.inspect {entity}` shows your component with its fields. `game.verb {verb, entity, args}`
calls any verb row by hand.

## Check a packaged character

- Verify that a fresh checkout includes every Rust module. A local ignore pattern such as
  `ai/` also matches `src/ai/`. Check missing files with `git check-ignore -v`.
- The generated `src/content.rs` contains names and asset macros. Declare `mod content;`
  in the crate root and use its macros at load sites. The generated catalog alone does
  not declare a runtime dependency. `asset!` returns a string for verbs like
  `play_montage`. For an effect, convert the name to an `AssetRef` with `.into()`.
- For a montage, inspect the stored clip id and slot, the target skeleton and the mask root.
  Check the exported player's log and sample actual poses while idle, running and jumping.
  A montage can advance its time without posing a mismatched rig.
- For an imported effect, check each emitter's omissions and approximations. Follow the
  [capture guide](../../apeiron-editor/references/review-and-capture.md) for moving effects
  and the [playtest guide](agent-playtest.md) for the packaged player.
- When several players are running, check the port in the intended player's log and
  connect with `ngine mcp connect --game --port <N>`.
  Never send input or quit to an unverified session.

## Making a spawned entity visible

A module spawns a PREFAB (authored in the editor, marked Spawnable): `apeiron_sdk::spawn(prefab, at,
rotation, velocity, lifetime)` or `spawn_at(prefab, x, y, z)` return the new entity, and a write
verb aimed at it in the same call lands on it. Wrap a prefab name you spell in code in
`apeiron_sdk::asset!("Villager")` (it is the same string): the export then ships that prefab even when
no level places it, and refuses by name a name that matches no asset (a name built at run time goes in
module.toml's `assets = [...]`). `me.spawn_copy(location)?` copies an
existing entity (`spawn_copy_with` sets `scale` and `lifetime`). A blockout shape from code is `e.set_primitive_visual("cube", LinearColor::rgb(0.8,
0.2, 0.2))?` on any entity (cube, sphere, plane, cylinder, cone, wedge, torus, capsule): it replaces the
entity's mesh, and a `spawn_copy` of it keeps the shape. It is presentation and not replicated, so
each peer shapes its own (a `site = "everywhere"` system).
