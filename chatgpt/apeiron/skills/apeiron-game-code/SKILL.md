---
name: apeiron-game-code
description: Write Apeiron Engine gameplay in Rust as a gameplay module on `apeiron_sdk` — scaffold it with `ngine new-module`, declare systems, lifecycle hooks, verbs, components and resources with `#[apeiron_sdk::system]` / `hook` / `verb` / `component` / `resource`, build it with `ngine module-build`, and keep the simulation deterministic. Use when gameplay needs real code rather than editor authoring, when creating a new Apeiron game or module, when adding a component, system or Blueprint-callable verb, or when asked how to extend Apeiron without editing the engine.
license: MIT OR Apache-2.0
compatibility: Requires a Rust toolchain (rustc at or above the SDK's rust-version; `ngine doctor` checks it) and the `ngine` CLI. No engine source is needed; a module depends on `apeiron-sdk` alone, which the engine install carries. (The `ngine` facade, for an engine-source game repo via `ngine new --facade`, is not published, so that shape needs an engine source checkout and a path dependency.)
---

# Write a game in Rust

Rust gameplay is a **gameplay module**: a crate in your project's `Modules/<name>/` that depends on
`apeiron-sdk` and nothing from the engine. The engine loads it, calls its systems every tick and
reads its declarations out of the built library. You never edit engine code and never need its
source. This is a game module without the engine checkout.

This is the code tier. The other tier, authoring scenes, materials and terrain in the running
editor, is the `apeiron-editor` skill. Most games need both: reach for code when you need state,
rules or per-entity work the editor's nodes cannot express.

## Scaffold, build, run

```bash
ngine new --template <id> "<Project dir>"          # a project from a template (ngine new --list-templates)
ngine new --template <id> --logic rust "<Project dir>"  # the same, its glue a Rust module in Modules/ (build it first)
ngine new-module --project "<Project dir>" my-game  # -> <Project>/Modules/my-game/ (--init makes a bare project first)
ngine module-build "<Project dir>/Modules/my-game"   # builds it; a running editor loads the fresh copy, even in Play
```

`ngine new --module my-game "<Project dir>"` does both steps at once: a new project (bare, or from a
`--template`) that already holds `Modules/my-game/`.
In the editor: Build Output ▸ Rust modules ▸ **New Module…** and **Build**; an agent uses
`game_module.new {name:"my-game"}`, `game_module.doctor {}` (is the toolchain ready?) and
`build.run {module:"my-game"}`, then polls `build.status` and reads `build.errors` (file:line in your
own source).

`module-build` builds the NATIVE library when `module.toml` targets native (every new module does:
`targets = ["native", "wasm"]`) and then the WASM side, printing every import the web tier refuses;
`--wasm` / `--native` build one side only, `--json` one report with the compiler's diagnostics.
**Which tier a shipped game runs:** a desktop export for the platform you are on whose pack is sealed
(the report's seal line says SEALED) runs the native library; the web, the dedicated server, another
platform and an unsealed pack run the WASM side, which every export builds itself. The export report
says it per module: `module <name>: native-library (…) — native speed: …` or `wasm (…) — WASM: <why>`.
Read the export report for the tier each module will run. The native tier
needs the person's project trust. Inspect the build result before assuming your
module loaded. See [build targets](references/build-configurations-and-targets.md).
Run the module build once before plain Cargo commands to set up the SDK registry.

## The SDK you have: two tiers

`apeiron_sdk` is generated from the engine's own verb rows, so a module calls the same gameplay a
Blueprint graph and a Rhai script call. Every verb is a method on an `Entity` handle
(`Entity::WORLD` is the `self` of a verb that acts on no entity) and returns a `Result`: a write the
engine refuses (an authority rule, a missing component) comes back as `Error::Refused { code, message }` (branch on `code`: `apeiron_sdk::refusal::DEAD_TARGET`, `AUTHORITY`, …) with the
reason, and a call made outside the engine (a `cargo test`) is `Error::NoHost`, never a crash.

Use the stable API by default. `sdk/REFERENCE.md` labels experimental
items that require the SDK's `experimental` feature. Check the installed
reference for availability and `Tick::host_supports` when you support multiple builds.

## Add gameplay with the SDK

Before implementing a gameplay system, check the installed reference and the running editor for
an existing owner. Try one end-to-end example. For an ability, grant it to the pawn, bind its
action and consume `events = [ability_activated]` in a gameplay-phase system. Filter by target and
event name. Read `ability_cooldown` for the HUD. A second press during cooldown should cause no
second activation. Keep the game-specific response in the module.

**A pawn's input** comes from its input glue: a Blueprint `Event/ProduceInput` handler or a Rust
`#[apeiron_sdk::input_producer]` that answers a `ProducedInput` (the move in a `MoveFrame`, plus any
action it overrides with `hold`). Every action the player's active input contexts bind already
reaches the pawn's intent, so a new action (`Fire`) is declared and bound, then read on the pawn
(`pawn.is_action_pressed("Fire")?`), with no producer change; an unbound action reads `false`. Look
is the player controller's. See [Pawn input](references/pawn-input.md).

For a character, follow the controller's input producer to the pawn and its source prefab. Check
the effective movement settings, including air jumps and landing buffer. Test tapping, holding
through landing and pressing again in the air separately. A jump animation can loop even when
the measured height shows a single arc.

- [Declare gameplay](references/declare-gameplay.md) shows component, resource, system,
  hook and verb examples, and `#[behavior]` (an actor's gameplay as methods on its component), including authority and state.
- [Test and spawn](references/testing-and-spawning.md) covers test doubles, editor
  verification and prefab assets.
- [Project services](references/project-services.md) covers replicated state, saving,
  settings and HUDs. Use [Networking](references/networking.md) for multiplayer.
- [Code tiers and plugins](references/code-tiers-and-plugins.md) compares native and
  WASM Rust, Rhai and Blueprint. Use the editor plugin SDK for editor tools. See
  [Blueprint exposure](references/blueprint-exposure.md) for exposing a verb to
  graph authors and [Custom rendering](references/custom-rendering.md) for render hooks.

## Letting an agent play your game (the agent door)

Full loop, op table and pitfalls: [references/agent-playtest.md](references/agent-playtest.md).

Export with the door (`ngine export --agent-door=drive`, or the Export dialog's Agent door row) and
attach an MCP client with `ngine mcp connect --game`: loopback and a per-run token, nothing to
configure. Every game serves one vocabulary, the same ops the editor's Play and a dedicated server
serve: `game.info`, `game.match`, `game.players`, `world.query`, `events.tail`, `gui.tree`, `gui.check`,
`game.screenshot`, `render.temporal_noise` / `render.flicker_stats` / `render.flicker_attribution` / `render.buffer_stability`
(still-frame shimmer as numbers, the pass and the buffer that cause it, the editor ops' body), `logs.tail` (Observe) and `input.action`, `input.aim_at`, `time.pause` /
`time.step` / `time.scale`, `gui.click`, `console.run`, `game.travel` (Drive); `agent.commands`
lists them all. Your module's verbs are reachable there exactly as in the editor: `game.verbs`
lists them and `game.verb {verb:"plugin.<module>.<name>", entity, args}` calls one, typed (a read
at Observe, a write at Drive). Every verb your module declares is also a console command under its
name (`verbs` lists them), so a module adds commands by declaring verbs. A console variable is
declared with `Entity::WORLD.declare_console_var_with("bot_speed", "1.5", DeclareConsoleVarOptions { help: "How fast bots run." })?`
(idempotent: call it from a `begin_play` hook) and read with `console_var("bot_speed")`; a module
runs any console line with `me.console_run("verbs orbit")?`. A Shipping export has no door at all.

## Determinism is a hard requirement

The simulation is hashed and replayed. Multiplayer, replays and crash reproduction depend on two
runs over the same inputs producing the same bytes, so a system must never read the wall clock, use
its own random source, or iterate an unordered collection. A module reads time from
`t.time()?` (game seconds since Play began; it stops while paused) or `t.tick` / `t.dt`, and draws random
numbers from `t.rng(entity, salt)` (a stream seeded by the session, the entity and the tick). The
full rules are in **[references/determinism.md](references/determinism.md)**. Read it before writing
your first system.

## Rules

- **Depend only on `apeiron-sdk`** (and ordinary crates). An engine crate is not in the install, and
  the module would not build anywhere else. When the SDK lacks something, check `game.verbs` and
  `Tick::host_supports`, compose it from existing verbs and declared state (or let a Blueprint or
  Rhai script do the engine side on an event), and file an issue naming the missing verb.
- **Physics is an interface, not an engine.** Query with `raycast`, `overlap_shape` and the sweeps
  (`gameplay/presentation-in-rust`), push bodies with `apply_impulse` / `apply_force`. The engine
  underneath (Jolt by default, or Rapier) is the PROJECT's choice (Project Settings ▸ Physics ▸
  Physics engine); never assume one (agents: `physics.caps`).
- **Trig, `exp`, `powf`: `apeiron_sdk::math`** (the same result on every machine and both builds).
- **Keep core simulation behaviour portable.** One source runs native and in the browser. Quality
  and non-core features may differ per platform; simulation semantics may not.
