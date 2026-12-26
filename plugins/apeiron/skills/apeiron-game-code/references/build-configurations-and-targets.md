# Build configurations and targets of a module

> Reference file of the `apeiron-game-code` skill. The code wins over this text.

## Targets: native and WASM from one source

`module.toml` says which libraries a module builds: `targets = ["native", "wasm"]` (what every new
module gets), or `["native"]` for a module that needs a vendor SDK or an OS crate that cannot build for
wasm32 (desktop only, full trust: ask the person first and give the feature a web fallback).

- **Native** is the default build (Build Output ▸ Build, `build.run {module}`, `ngine module-build`):
  the library lands in the module's `native/` folder and the editor loads a fresh copy, even in Play.
  It loads only in a TRUSTED project (Build Output ▸ "Trust this project…", a person's choice);
  otherwise the WASM build runs and `build.status` says why.
- **WASM** is what the web, template and server exports ship; they build it themselves, and
  `ngine module-build --wasm` (Build Output ▸ Build WASM, `build.run {module, wasm:true}`) builds it on
  purpose. Floats round alike on both (the native profile turns off fused multiply-add), so both
  builds hash the same.

## Profiles

The module's `Cargo.toml` carries the two profiles the engine builds with: `[profile.release]`
(the WASM build: small, a panic traps and the engine parks the module) and `[profile.native]`
(inherits release at `opt-level = 3`; a panic is caught at the C boundary and parks the module, and
the editor keeps running).

- **Build iterates.** Build Output ▸ Build, `build.run {module}` and `ngine module-build` inherit those
  profiles and add quick-rebuild settings (incremental, 16 codegen units, LTO inside the crate only). The
  optimisation level and float rule stay, so the simulation is the same and the speed is close. `build.status` and
  the profiler call it an "iteration build".
- **An export ships.** Every export builds the two profiles as written. `ngine module-build --release`
  makes that build in place: use it to measure a module's cost, and before `ngine plugin-pack`, which
  refuses an iteration build.

A native module is an ordinary library in the editor process: attach a debugger to it. Build keeps
file and line; add `debug = true` under `[profile.native]` to see variables too.

## Exports

`ngine export <Project>` (or the Export dialog, `project.export`) builds the module's side each
target needs and prints one line per module with its tier and the reason:

| Export | A module with `targets = ["native", "wasm"]` runs | Report line |
|---|---|---|
| Desktop, this machine's platform, sealed pack (seal line says SEALED) | its native library, shipped beside the player (the WASM side ships too, as the fallback) | `native-library — native speed: …` |
| Desktop from a source checkout (the player is built here) | linked into the player | `native-static — native speed: …` |
| Desktop for another platform | WASM (this machine cannot build that platform's library) | `wasm — WASM: … another platform` |
| Desktop with no pack key (UNSEALED) | WASM (only a sealed pack may vouch for a library beside the game) | `wasm — WASM: the pack is not sealed …` |
| Web | WASM (the browser has no native tier) | `wasm — WASM: the browser …` |
| Dedicated server | WASM (it cannot link game code) | `wasm — WASM: the dedicated server …` |

A module whose native build fails ships WASM with a warning naming the error, and a `["wasm"]`-only
module always runs WASM. The game loads a native library only when its sealed pack lists the file's
exact hash, so a replaced one runs the WASM side. A native-only module (`["native"]`) refuses every
export that cannot run native code. The export's build configuration (Development, Test, Shipping) picks the player template, and
with it the agent door: [agent-playtest.md](agent-playtest.md).
