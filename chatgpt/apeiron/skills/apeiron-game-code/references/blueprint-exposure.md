# Exposing Rust to Blueprint, and scaffolding code from the editor

## A module verb is a node in every tier

This is the designer-facing half of the code tier: you write the capability once in Rust, and
Blueprint assembles the game out of it. A **verb** is one registry row, so the same function is a
Blueprint node, a Rhai function, an import other modules call and an agent op
(`game.verb {verb:"plugin.<module>.<name>"}`):

```rust
/// Heals the target by `amount`, up to its max_health; answers the new health.
#[apeiron_sdk::verb(write, display = "Heal By", category = "Combat")]
pub fn heal_by(call: &VerbCall, amount: f64) -> Result<f64, Error> {
    let max = call.target.attribute("max_health")?;
    let now = (call.target.attribute("health")? + amount).min(max);
    call.target.set_attribute("health", now)?;
    Ok(now)
}
```

- `read` (a pure node with no exec pins: answers, changes nothing, runs on every peer) or `write`.
- The first parameter may be the call (`&VerbCall`: `call.target`, the tick); every other parameter
  is an argument, typed from its Rust type: `bool`, `i64`, `f64`, `&str` / `String`, `Entity`,
  `DVec3`, or `#[ty("enum<easy | hard>")]` before it for a choice. The return follows
  `Result<R, Error>` the same way.
- Keys: `display` and `category` (the node in the palette), `doc` (default: the doc comment's first
  paragraph), `name` (default: the fn's name), `rhai` (the Rhai function's name), `targeted = false`
  (no target pin: a verb about the world), `authority = any` (a write that also runs on a client),
  `returns`, `export`, and the declared state it reads and writes (a system's keys): `query`,
  `writes`, `resources`, `writes_resources`.
- A verb reads and writes the module's declared components and resources like a UFUNCTION reads
  its object's UPROPERTYs: `query = [RangeCourse]` shows it the rows, typed
  (`call.component::<RangeCourse>()`, `call.component_of::<RangeCourse>(e)`; a targeted verb sees its
  target, a `targeted = false` one every holder), `call.resource::<R>()`, and `call.write(e, &v)` /
  `call.write_resource(&r)` land when it returns, on the authority. The shooter sample's
  `match-modes` verbs set the mode and its rules that way.
- The engine row's specifiers: `keywords = ["heal", "cure"]` (palette search), `deprecated = "use
  …"` and `since = "1.2"`, `presentation` (a write touching only client-local presentation: the
  HUD, audio), `batched` (a whole-array form), `#[default("10")]` before a trailing parameter, and
  `latent = ["done(score: int)", "failed(reason: string)"]` (with `reentry`): a latent write starts
  a wait and answers its handle; end it later with `apeiron_sdk::finish_wait(handle, "done",
  "{\"score\": 3}")`, and Blueprint resumes on that outcome's exec pin.
- A list, a map or a record argument is `#[ty("list<int>")]` / `#[ty("{x: float, y: float}")]`
  before a `Vec` or an `apeiron_sdk::Json` parameter.
- An `Entity` argument is a live entity: a call that passes none is refused before the verb runs.
  `#[ty("entity?")]` before it lets a caller pass none, which arrives as `Entity::WORLD`. An engine
  verb whose doc says a parameter "may be no entity" takes `Entity::WORLD` there.
- Not available to modules yet: a construction-script verb (one the editor's construction script
  may run on an instance's own parts; the engine-only `construction` key).

Build the module and the node appears in the Blueprint palette under its category, loadable from
saved graphs, and in `game.verbs` for agents: one declaration, every door. Rebuilding during Play
hot-reloads it.

A module fills the engine's own registries with read verbs: behaviour-tree leaves
(`#[apeiron_sdk::behavior_node]`), anim pose nodes (`#[apeiron_sdk::pose_modifier]`), and through a
`[[fill]]` in `module.toml` input modifiers, input triggers, EQS tests and generators and
perception senses (recipe `gameplay/ai-in-rust`). Loom (world-graph) nodes are not available to
modules yet.

## Scaffolding from inside a running editor

You do not have to leave the editor to add code. These write into a module under `Modules/`,
undoably:

| Op | Writes |
|---|---|
| `game_module.new {name}` | a new module from the SDK's template (Build Output ▸ Rust modules ▸ New Module…) |
| `game_module.new_component {module, name, fields}` | a `#[apeiron_sdk::component]` struct (`resource:true` for a `#[apeiron_sdk::resource]`) |
| `game_module.new_system {module, name, query, writes}` | an empty `pub fn` under its `#[apeiron_sdk::system(...)]` |
| `game_module.new_verb {module, name, kind:"read"}` | a `#[apeiron_sdk::verb(read)]` pure node |
| `project.new_script {name, target}` | a Rhai gameplay script: content, not code |
| `code.list {glob}`, `code.search {pattern}` | find files and text in your project's code |
| `code.read {path}` | reads a file and answers its hash |
| `code.edit {path, expect_hash, edits}` | replaces `old` with `new` in a file: the real body after a scaffold |
| `code.write {path, text}` | creates a file, or replaces a whole one |

Then `build.run {module}`, poll `build.status`, read `build.errors`.
