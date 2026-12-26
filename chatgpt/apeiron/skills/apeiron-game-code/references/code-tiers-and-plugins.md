# Code tiers and editor plugins

## The tiers, and when to use which

| Tier | Iterate by | Reach for it when |
|---|---|---|
| **Rust module** (`targets = ["native", "wasm"]`, what every new module gets) | `ngine module-build` / Build Output's Build / `build.run {module}` build NATIVE, then the WASM side; the editor loads a fresh copy, even in Play | the default for gameplay SYSTEMS: engine-class speed with no engine source; the web, template and server exports build its WASM side from the same source |
| **Rust → native-ONLY module** (`targets = ["native"]`) | as above | a vendor SDK or OS crate that cannot build for wasm32: full trust and desktop-only, so ask the person first and give the feature a web fallback |
| **Rhai script** | live, no rebuild | the live-iteration and modding tier: behaviours, dialogue, quest triggers, formulas, live-ops events, UI scripts, player mods; sandboxed, deterministic, fuel-limited |
| **Blueprint** | live, no rebuild | the wiring layer: designer-facing logic, event wiring, presentation, anything you want visible in a graph |

**The workflow:** build the capability in Rust, expose
it as a verb (a Blueprint node and a Rhai function at once), do the final wiring in Blueprint, and
put what you tune constantly or open to modders in Rhai. Heavy per-entity work stays in Rust.
`ngine.recipes {name:"gameplay/code-tiers"}` is the chooser; the Rust recipes are
`gameplay/rust-module-state`, `gameplay/rust-components-and-systems`, `gameplay/abilities-in-rust`,
`gameplay/ai-in-rust` and `gameplay/presentation-in-rust`.

**Module basics:** the attribute map, the state rule, debugging and the measured cost of each tier: [module-basics.md](module-basics.md).
How a verb becomes a node, and the ops that scaffold code from inside a running editor:
[blueprint-exposure.md](blueprint-exposure.md).

**An editor tool, not gameplay?** That is a run-time editor plugin, not a module: `ngine new-plugin
--kind editor <name>` writes a crate on `apeiron-sdk-editor` (the editor-plugin SDK the install
ships beside `apeiron-sdk`; no engine source) with one `EditorModule`: panels as data (`Doc`:
rows, plus card grids `Doc::cards`, toned badges `Doc::badges`, file drop targets
`Doc::drop_target`, copyable labels `Doc::copyable`, and the rows an engine module's Details
section uses: `Doc::heading`, `Doc::note`, button rows `Doc::buttons` (`EventKind::Button`),
`Doc::number`, `Doc::code` and `Doc::typed`),
commands, agent ops (`plugin.<name>.<op>`), Details sections and undoable edits (`host::execute`,
one Ctrl+Z step each), a settings page (`Declare::setting`; secrets in the OS keychain with the
`secrets` grant), HTTP through `host::http` + `host::poll` (`net:<host>` per host), asset import and
placement (`host::import_asset`, `host::place_entities`, `host::attach_components`; `asset-import`),
large downloads kept in the editor (`HttpRequest::keep_body()` with `max_download_mb` in
`plugin.toml`: the response carries a `host::Body` handle, `host::read_body` reads a slice,
`host::import_body_async` imports it without the bytes entering the module), large uploads
sent from a file the person picked or dropped (`host::body_from_file(path)` with `max_upload_mb`,
then `HttpRequest::body_from(&body)`: the editor streams it, an agent cannot name a path),
editor events, a viewport overlay and exporters. `ngine plugin-pack --key <your key file> .` points
the crate at this install's SDK, builds it for `wasm32-unknown-unknown` and packs it (signed; `ngine
plugin-keygen <file>` makes a key, `--unsigned` packs one only a project that trusts local unsigned
plugins installs); a build cargo refuses writes no package. Install the `.ngplugin` from Window >
Plugins. It runs sandboxed with only the capabilities its `plugin.toml` grants; a call without its
grant answers `Err` naming the grant to add.
