# Determinism is a hard requirement

The simulation is hashed and replayed. Multiplayer, replays, the golden tests and crash
reproduction all depend on two runs over the same inputs producing the same bytes. A system that
breaks this does not fail loudly: it desyncs a playtest days later, on someone else's machine.

## The four rules

| Do | Never |
|---|---|
| key on the tick: `t.tick`, `t.dt`, `t.clock()?.elapsed` (simulated seconds since Play began) | read the wall clock (`std::time`) |
| draw random numbers from `t.rng(entity, salt)`: a stream seeded by the session, the entity and the tick (`next_f64`, `range_f64`, `range_i64`, `chance`) | use a random source of your own, or seed from the clock |
| iterate a sorted or query-ordered collection (sort rows by `Entity` when you collect them) | iterate a `HashMap` / `HashSet` |
| do position maths in `f64` (positions are `DVec3` for large worlds), and trig through `apeiron_sdk::math` | accumulate in `f32`, or call `f32::sin` and friends (they round differently per platform) |

Each one has the same shape: something that varies between two runs of identical inputs. The wall
clock varies with when you ran it, an unseeded RNG with the process, hash iteration with the
allocator and the insertion history, and `f32` accumulation with the order the additions happened
to occur in.

```rust,fragment
let mut rng = t.rng(me, 7);                        // the same numbers on every peer, every replay
let spread = rng.range_f64(-0.02, 0.02);
let (s, c) = apeiron_sdk::math::sin_cos(spread);   // not f64::sin_cos
```

The float rule is enforced: every module build (the editor's Build, `ngine module-build`, an
export's module side) compiles your crate through clippy with the SDK's own list of per-machine
float functions denied. `f64::cos` fails the build with `use of a disallowed method` and the note
`use apeiron_sdk::math::cos`. The list is the SDK's (`templates/clippy.toml`); your module holds
no copy, and `cargo clippy` in its folder reads the same one. A single call you know is safe (a build
script, a cosmetic-only value) can carry `#[allow(clippy::disallowed_methods)]`; that is your
visible choice. A toolchain without clippy is refused with `rustup component add clippy`.

## Gravity

Gravity is the project's, never 9.81: read it with the `gravity_at(location)` verb (world gravity
bent by gravity volumes). `set_world_gravity(gravity)` changes the world's while the game runs
(authority; clients follow). `apeiron_sdk::math::launch_velocity(from, to, speed, gravity, high_arc)`
solves a lob or a flat shot against it (`None` when out of reach).

## Why `f64` for positions

Positions are `DVec3` because Apeiron targets large worlds. Accumulating a position in `f32` loses
precision as you move away from the origin, and (the part that breaks determinism rather than
just looking bad) it loses a *different* amount depending on the order the contributions were
summed in. Do the maths in `f64` and convert once at the end if you need `f32`.

## Native and WASM agree

A module builds native by default and as WASM for the web. The native profile passes
`-Cllvm-args=-fp-contract=off`, so floats round as on WASM (no fused multiply-add), and both builds
hash the same. State lives in declared components and resources, never in statics: a WASM build
starts each tick from a fresh instance. If native and web disagree, build WASM
(`ngine module-build --wasm`) and compare the sim hash.

## Parallel work stays deterministic

`apeiron_sdk::jobs::det_par_map` / `det_par_reduce` split a system's rows into chunks with the
engine's chunk contract, so the result is the same however many threads run it (a WASM guest runs
the chunks in order on one thread; a native module's run on the engine's pool). A chunk is a pure
section: verbs, spawns and writes inside it are refused on every path. Seed a chunk's random stream
with `jobs::seed_for`.

## Deterministic lockstep sessions

Lockstep (every peer runs the same game by exchanging only inputs and commands: the RTS and
fighting-game model) is a session a module game asks for:

- Host and join with `host_session(..., net_model = "lockstep")` / `join_session(...)`: `max_players`
  is the fixed roster (2 to 8, the host is peer 1), the advertisement carries the model, so a joiner
  that found the session in a search joins it with no extra argument; an address typed by hand
  or a game relay's join code passes `net_model = "lockstep"`. The host's `turn_ticks` (default 1) is
  the command turn: orders take effect on ticks that are a multiple of it, on every peer. The match starts when every seat is taken; a player leaving ends
  it for everyone. In the editor, test it with Game panel › Lockstep session
  (`session.lockstep_start`). It names, in the Message Log and in `session.state`'s
  `last_outside_write`, whatever was changed between two ticks (by a button handler, say) and on which
  entity: that changed one machine only. Send a command instead.
- Every player needs the same version of the game. A joiner with another engine build or other
  simulation content (levels, meshes, graphs, data tables) hears `version_mismatch` with what to
  install, before its level opens, and takes no seat. Textures and sounds may differ. Your
  module is compared by the source it was built from (its `src/`, `Cargo.toml`, `Cargo.lock`, path
  dependencies and included files), so native, web and server builds of one source play together and
  an edited one is refused as `game_module`. Commit `Cargo.lock`, and build with Build Output's Build,
  `ngine module-build` or an export: a module cargo built by hand names no source, is refused online,
  and an export will not ship it. A game run from an
  unpacked project joins only another unpacked project, so test between machines with exports.
- Save variables: every player starts on the host's, so a tick may read and write them (at most 64 KiB in
  all, else hosting is refused and names the largest). Names that start with `local.` or `ui.` stay each
  player's own and differ: never decide anything in a tick by one. The host keeps what the match changed;
  a joiner gets its own back with the level that opens after the match, and until then saves `local.*`
  only. To reward every player, write `local.reward` in the match, then add it to the player's own
  variable in the menu level.
- Declare your orders in `module.toml`: `[[command]]` with `name = "rts.move"` and
  `fields = ["units: list", "x: float", "z: float"]` (types `bool int float string entity vec3
  list`; `command`, `peer`, `tick` and `value` are reserved). A send whose payload does not match
  is refused at the send, naming the declaration, and both peers must declare the same set (the
  handshake refuses otherwise).
- Send with `engine-send-command(command, payload-json)`; every peer hears each stepped order as
  the `tick_command` event (`events = ["tick_command"]`): the event's name is the order, its args
  are the payload fields plus `command`, `peer` and `tick`, in the same order on every peer. Rhai
  hears `fn on_tick_command(name, args)`, Blueprint `Event/OnTickCommand`.
- A HUD button sends one with no code: its action is `command:buy:sword`. The text, then a slider's or
  toggle's new value, fill the declared fields in order.
- Code one machine runs may not change the match: a HUD action's handlers (`bp:`, `event:`) and a module
  system with `site = "client"`. They read the match, drive the HUD, sound, camera and debug drawing, set
  `local.*` and `ui.*` save variables, and send commands. Any other write, spawn, effect, timer or wait is
  refused and named (Message Log; a module's own log), and a graph variable or `mem` value set there is put
  back. Make the change in the handler of the command.
- The answer to a save or an online request (`on_save_result`, the outcomes of `find_sessions`,
  `submit_score`, `call_backend` and the like) comes at another time on every machine, so its handler is
  code of one machine as well, whoever asked. To use the answer in the match, send it as a command. A tick
  that asks does so on every machine; an ability cannot wait for such an answer. A request the machine could
  not queue ends on `failure` too, so handle that outcome.
- An animation notify marked Cosmetic, or one on a clip without an anim graph while Sim notifies is off,
  crosses in a drawn frame, so its handler is code of one machine: it may sound and shake, not deal damage or
  spawn an effect. Untick Cosmetic (or tick Sim notifies) and it fires in the tick on every machine.
- A tick that reads what only this machine knows (the cursor, the view, `is_locally_controlled`, a user
  setting, a console variable, `local.*`) is one machine's from that read on. In Rhai and Blueprint the
  rest of that run may only show things and send commands, so order matters: write to the match first, read
  last. A refused write names the read. A module system of the match is refused the read itself: use a
  `site = "client"` system. An interface call or validator that made such a read gives no answer, and the
  Message Log says so.
- The engine cannot tell that for a field read by name (`get_field`, `get_field_json`) or for a place: a
  camera's fields, and where a camera, the sun or the moon is, move with each machine's frames.
- Only a `site = "client"` system hears an event a HUD action raised; a system of the match is told in the
  module's log that it did not. Keep no match state in a module's memory that both kinds of system write:
  the engine cannot see it.
- A tick that sends a command does so on every machine, so the match gets one per player. Send from a HUD
  action or a `site = "client"` system.
- Commands belong to lockstep and to a game played alone. A client/server game refuses them: use
  `send_to_server`.
- A Loom you spawn cooks inside the next tick on every peer, collision included, whatever the
  project's cook latency says. The match waits for a slow cook: spawn heavy ones before the action.
- In the editor's lockstep Play a Loom placed in the level cooks again in that tick too, when what it
  reads moves. An exported level holds its result baked and never cooks it again: what must change shape
  in a shipped match is a Loom you spawn.
- An effect you spawn exists at the end of the same tick on every peer, with the same entity, and
  ends on the same tick: by its lifetime, by `stop-effects`, or when its longest particle life is over.
  An effect whose particle lifetime has no limit ends only by a lifetime or a stop. Its particles are
  for show and differ per machine.
- A Spline Mesh you add, bend or remove has its new collision at the end of the same tick on every peer,
  and so does a spline end welded to something you move. The meshes the level, its streamed cells
  and the spawnable prefabs collide with are in memory before the match starts. Any other one (named by a
  computed id, or bent by a Spline Mesh in a streamed cell of an exported game) that is not in memory is read there and then, which holds the match for the read, and the log
  names it with the milliseconds: ask for it early (`request_assets`) before the action.
- A character's animation is the same on every peer where the match depends on it: a graph with a notify
  that is not cosmetic or with a change of state, one your code reads (state, parameter, curve, socket),
  one that carries a trigger or a body. A graph first read mid-match starts over from its entry state on
  that tick. Read it on every peer or on none: a read made only for the local player parts the peers.
- The whole sim must be deterministic (the rules above). Cross-architecture lockstep (x86_64 with
  aarch64) is not promised yet.
