# Modules: how they map to the SDK

- **A module is your game module**, with no engine source: `Modules/<name>/` against `apeiron-sdk`.
  Per-entity state is a `#[apeiron_sdk::component]` / `#[apeiron_sdk::resource]` struct; its limits and display
  (`min`, `max`, `units`, `read_only`, `default`) go in `#[field(...)]` on the field;
  `is_locally_controlled()` tells a client its own player; `raycast_rewound` is a server-rewound hitscan;
  a per-tick update is a `#[apeiron_sdk::system(query = [...])]` fn (write whole columns with `Tick::column_mut`; over
  thousands of entities add `in_place = [Transform]` so the native build makes no copy: such a system may call no read verb);
  start-of-play code is a `#[apeiron_sdk::hook(begin_play)]`; a callable function is a `#[apeiron_sdk::verb]`.
  There is no code generator to run: the attributes carry each declaration into the built library. Build
  loads a fresh copy (even in Play). A desktop export built from engine source links native modules into one
  executable (an installed player template runs each module's WASM side, so a native-only module refuses it; exported
  for your own platform with a sealed pack it also ships and runs each module's native library, checked by hash).
- **Native is the default:** `ngine new-module`, New Rust Module and `game_module.new` scaffold
  `targets = ["native", "wasm"]`; Build, `build.run {module}` and `ngine module-build` build native, then the
  WASM side, naming every import the web tier refuses. These are quick-to-rebuild iteration builds; an export builds
  the shipped version, and `ngine module-build --release` makes it in place, to time it.
- **The same source on the web:** the web, template and server exports build the WASM side themselves; `ngine module-build --wasm` builds only
  it. Floats round alike (no FMA in the native profile), so both builds hash the same unless the module keeps state
  the tiers treat differently (native is full trust and keeps its memory; WASM starts each tick fresh).
- **State rule:** a WASM build starts each tick from a FRESH instance — statics and globals do not survive. Native
  keeps them, but the same source must behave the same on the web, after a hot reload and on a late-joining client,
  so persistent state is ALWAYS a declared component or resource.
- **SDK surface only:** depend on `apeiron-sdk` and ordinary crates, never an engine crate. When the SDK lacks
  something: check `game.verbs` and `Tick::host_supports`, compose it from existing verbs and declared state (or let a
  Blueprint or Rhai script do the engine side on an event), and file an issue naming the missing verb (the SDK is
  generated from the engine's verb registry).
- **Debugging.** `logs.tail {contains:"[module "}` reads module output from the Output Log in the
  editor or a game build. The editor's `log.tail` also records `apeiron_sdk::log` output at every
  log level. In a system that runs every tick, log a failure with `apeiron_sdk::warn_once!` /
  `error_once!`: said once per call site, then counted. `ngine module-build --json` gives compiler errors with
  file:line (`warnings` counts your crate only; the SDK's own and linker chatter are `sdk_warnings`). A native module is an ordinary library in `app-native`, so attach a debugger to it (file and line are
  there; `debug = true` under `[profile.native]` adds variables). A panic parks the module: the editor
  shows an error naming the system, the message and the source line, and the game runs on without that module until
  it is rebuilt or restarted (`game.door {op:"game.restart_module", args:{name}}`).
  A hard fault names the loaded modules at the next start (Safe Mode: `NGINE_SAFE_MODE=1`). If native and web
  disagree, `ngine-test --module-tier parity` runs a scenario on both tiers and names the first tick whose sim
  hash differs and the module.
Use `ngine-test --module-tier parity` to check that the same scenario behaves
consistently across module tiers. Profile your own scenario before choosing a
build target. For many targets, use batched SDK verbs such as
`Entity::has_tag_all` or `Entity::add_tag_all`. Blueprint offers corresponding
array inputs. In the editor, `game.verb {verb, entities:[...]}` uses the
same batch shape.
