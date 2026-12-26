# Declare gameplay in Rust

## Declare once, in the code

These attributes do what a `module.toml` table and an export line did: each item is written once and
the build carries its declaration to the engine inside the library. `module.toml` keeps only the
module's identity (`name`, `targets`, `native`, `wasm`, `memory`, `assets`, `gpu`). `gpu = "gpu.json"` is the
module's own rendering, declared as data (compute, G-buffer, post, upscaler and material-domain passes):
[custom-rendering.md](custom-rendering.md), worked sample `samples/custom-rendering`.

```rust
/// An entity that circles a centre the designer sets in Details.
#[apeiron_sdk::component]
pub struct Orbit {
    /// Distance from the centre.
    #[field(default = 3, min = 0, max = 1000, units = "m")]
    pub radius: f32,
    /// How fast it goes round.
    #[field(default = 1, min = -50, max = 50, units = "rad/s")]
    pub speed: f32,
    /// The centre, X.
    pub center_x: f64,
    /// The centre, Z.
    pub center_z: f64,
}

/// Game-wide tuning, kept on one entity ("OrbitTuning (module resource)").
#[apeiron_sdk::resource]
pub struct OrbitTuning {
    /// Multiplies every orbit's speed.
    #[field(default = 1, min = 0, max = 10)]
    pub speed_scale: f32,
}

/// Every tick: put each orbiter on its circle.
#[apeiron_sdk::system(query = [Orbit], resources = [OrbitTuning])]
pub fn orbit(t: &Tick) -> Result<(), Error> {
    // No resource yet: its Default is the declared defaults (speed_scale 1).
    let scale = f64::from(t.resource::<OrbitTuning>().unwrap_or_default().speed_scale);
    let time = t.time()?;                              // game seconds since Play began
    for (e, o) in t.component::<Orbit>()?.iter() {
        let (s, c) = apeiron_sdk::math::sin_cos(time * f64::from(o.speed) * scale);
        let r = f64::from(o.radius);
        e.set_pos(DVec3::new(o.center_x + r * c, 0.0, o.center_z + r * s))?;
    }
    Ok(())
}

/// BeginPlay of each orbiter: tag it, so a Blueprint or a HUD can find the orbiters.
#[apeiron_sdk::hook(begin_play, query = [Orbit])]
pub fn orbit_begin(t: &Tick) -> Result<(), Error> {
    for ev in t.events.iter() {
        if ev.kind == EventKind::BeginPlay {
            ev.target.add_tag("Orbit.Active")?;
        }
    }
    Ok(())
}

/// The target's orbit radius in metres; 0 without an Orbit.
#[apeiron_sdk::verb(read, category = "Orbit", query = [Orbit])]
pub fn orbit_radius(call: &VerbCall) -> Result<f64, Error> {
    Ok(call.component_of::<Orbit>(call.target)?.map_or(0.0, |o| f64::from(o.radius)))
}
```

**An actor's own gameplay goes in methods on its component.** `self` is the component of the entity the
method runs for, written back when it changed; `me` is that entity:

```rust
/// A lamp that goes out when hit and lights itself again.
#[apeiron_sdk::component]
pub struct Lamp {
    #[field(default = true)]
    pub lit: bool,
    pub hits: i32,
}

#[apeiron_sdk::behavior]
impl Lamp {
    fn on_damaged(&mut self, me: Entity, hit: apeiron_sdk::event::Damaged) -> Result<(), Error> {
        if hit.amount > 0.0 {
            self.lit = false;
            self.hits += 1;
            Self::RELIGHT.start(me, 3.0)?;             // the constant is the #[timer] method's name
        }
        Ok(())
    }

    #[timer]
    fn relight(&mut self, _me: Entity) -> Result<(), Error> {
        self.lit = true;
        Ok(())
    }

    #[tick(every = 60)]                                // a system's keys: every, phase, site, after…
    fn report(&self, me: Entity, t: &Tick) -> Result<(), Error> {
        if !self.lit {
            apeiron_sdk::log(&format!("{me:?} is out at tick {}", t.tick));
        }
        Ok(())
    }
}
```

- **`#[apeiron_sdk::behavior]`** on `impl MyComponent`: `on_<event>` hears any event kind that fires on
  `me`, the lifecycle ones included (`on_begin_play`), with its payload struct from `apeiron_sdk::event`
  or without it; `#[timer]` runs when its timer does; `#[message]` hears a `#[channel]` struct on a
  channel `me` listens to (`me.listen`); `#[tick]` runs every tick. Each may also take `t: &Tick`; other
  methods are yours to call. A misspelt `on_…`, payload or timer does not compile. Keys on the attribute
  (`reads`, `resources`, `without`, `optional`…) reach all of them. With no `#[tick]` it costs nothing
  while nothing happens. An error stops that entity's method, not the others.
  It writes plain systems: `lamp_lifecycle` (a hook), `lamp_events`, and `lamp_report` per `#[tick]`,
  run in that order, which `after` / `before` and a test (`TickBuilder…run(lamp_events)`) can name.
  Handlers run on the authority; `#[tick(site = predicted)]` predicts one method.
  **Write a plain `#[system]`** when "me" is not the entity the event fired on (a score that counts every
  death, a hit marker on the shooter) or the work is over many entities at once.
- **`t.update::<Lamp>(|me, lamp| …)`** and **`t.update_on_events::<Lamp>(|me, lamp, ev| …)`**: the same
  loop (copy, run, write what changed) inside a system you declare yourself.
- **`#[apeiron_sdk::component]`**: state the engine stores on entities. It appears in Details ▸ Add
  Component and `scene.add_component`, is editable field by field, saved with the scene and the
  game, folded into the multiplayer state hash, and replicated (`replicate = owner`, `broadcast`,
  `skip_owner`, `initial_only` or `false`; `save = false` keeps it out of saves). Field types:
  `f32 f64 i32 u32 i64 u64 bool u8`, `Entity` (a real entity reference: saves, prefabs and
  replication remap it, Details shows a picker), `Vec3`, `DVec3`, `Quat`, `LinearColor`, `FloatCurve` (keys, `#[field(default = "0:12, 40:6")]`, read with `.eval(x)`), and `String`, `Vec<T>`, `BTreeMap<K, V>` (K an integer, bool
  or String), `Option<T>` (a value that may be absent: `target: Option<Entity>` starts at `None`, Details
  shows it unticked, `scene.set_component_field` clears it with `null`; no `default` or bounds, and not of an
  enum, which gets a first case meaning none), `#[apeiron_sdk::record]` structs (a team list, a score per team; Details
  shows lists and maps with the list / map drawer, any tier reads them with `engine.get_field_json`)
  and `#[apeiron_sdk::enumeration]` enums (`pub enum Mind { Idle, Chase, Attack }`: unit cases, the
  first is the default, `#[field(default = Chase)]` picks another; Details shows a dropdown and
  `scene.set_component_field` takes the case name — never a `u32` with a hand-written `from_u32`),
  and `AssetRef` with its catalog kind (`#[field(asset = "vfx")] pub hit_fx: AssetRef`: Details
  shows that kind's asset picker and stores the id, so a rename never breaks it).
  A field takes `#[field(default = 3, min = 0, max = 1000,
  units = "m", read_only)]` (every key optional): Add Component starts it at
  `default` (the struct's `Default` is the same), Details clamps to `min..=max` and shows `units`,
  `read_only` greys it in Details and refuses an agent write (runtime state your system writes), and its
  `///` comment is the Details tooltip. A list, map or record field's `default` is its JSON, the JSON
  `scene.set_component_field` takes (`#[field(default = r#"[{"name": "Slash", "damage": 20}]"#)]`;
  a record key left out keeps its own default); the engine refuses a mismatch when it loads the module.
- **`#[apeiron_sdk::channel(name = "Quest.BossDied")]`**: a message the module broadcasts, one struct
  per channel (`pub struct BossDied { pub boss: String, pub killer: Entity, pub points: i32 }`; fields
  `bool`, integers up to `i64`, `f32 f64`, `String`, `Entity`, `DVec3`, `Vec3`, `LinearColor`). Send it with
  `BossDied { .. }.broadcast(source)?`; a listener's system (`events = [custom]`) reads it with
  `BossDied::read(&ev)` (`None` for another channel's). `game.channels` lists it once the module is
  built, a payload that does not fit is refused, and a Blueprint `Event/OnCustom` of that name has
  typed pins while you edit.
- **Content names: `src/content.rs`.** The engine writes it before every module build from the
  project's content: input actions, gameplay tags, anim-graph variables, assets by kind, each
  montage's sections, notifies and warp targets, and the engine's registered names (movement modes
  and modifiers, collision profiles, audio buses: compare `t.movement_mode()` against
  `content::movement_modes::FALLING`, never a string literal), as `&str` constants (`content::actions::ATTACK`,
  `content::tags::KNIGHT_BLOCKING`, `content::montages::am_attack::sections::COMBO1`,
  `content::assets::vfx::fx_hit_sparks!()`: an asset is a macro that also declares it, so an export
  ships what the code uses). Name content through them, never a string literal: a typo
  is a compile error, and Play names any constant whose content was renamed or deleted since the
  build, with the likeliest current name. `lib.rs` declares it once (`pub mod content;`); never edit it.
- **`#[apeiron_sdk::resource]`**: game-wide state on one entity; a system reads it with
  `resources = [Name]` (`t.resource::<R>()`) and writes it with `writes_resources = [Name]`
  (`t.write_resource(&r)`).
- **`#[apeiron_sdk::system(...)]`**: `query` (empty: a resource-only system, shown no entities), `writes` (the components it may
  `t.write(e, &value)`), `events` (the gameplay events it hears in `t.events`: `begin_overlap`, `hit`,
  `damaged`, `death`, `custom`, `net_event`, `anim_notify`, `gameplay_cue`, ...), `phase`
  (`gameplay` default, `pre_physics` before the rigid-body solver, `brains` where an AI decides, `pre_move` before the
  character mover, `post_physics`, `late`; only `gameplay` systems hear `events`, so to show one on a HUD let a
  `gameplay` system write a component or resource and let the `late` system read it), `site`, `every = N` (run every Nth tick: a perception
  raycast at 10 Hz is `every = 6` on a 60 Hz tick; the events of the skipped ticks wait for it), `changed`,
  `without`, `any = [Tree, Field]` (at least one of them), `up = [Building]` (a strict Parent
  ancestor carries it), `optional = [Shield]` (a component an entity may lack: it filters nothing;
  `t.component_of::<Shield>(e)?` is `None` without one, and an engine component's columns come from
  `let v = t.optional::<Lifetime>()?`, `v.columns()`, `v.index_of(e)`), `views = [trees(query = [Tree,
  Transform], without = [Stump])]` (a read-only set of OTHER entities, read with `t.view("trees")?`:
  `entities()`, `columns()`, `component::<C>()`; indexes are the view's own; every match is copied each
  call, so name few components. Views are READ-ONLY: `t.write` to an entity you only see through one is
  `Error::NotShown`. To write two kinds of entity in one system, put both in the main query:
  `query = [Transform], any = [Hero, Gun], optional = [Hero, Gun], writes = [Hero, Gun]`, then
  `t.component_of::<Gun>(e)?` tells which kind `e` is; else change the other entity with a verb. For ONE entity's place ask `e.world_location()` instead),
  `reads = [Team]` (a component of ONE other entity, asked for when you know which: `attacker.get::<Team>()?`
  is `None` when it has none; hooks and verbs take `reads` too, and a name left out is refused), `added`,
  `stats`, `after` / `before` (order inside the phase; otherwise systems run in
  export-name order on every tier; `"engine/death_system"`, `"engine/respawn_tick_system"`,
  `"engine/kill_z_system"`, `"engine/game_state_system"`, `"engine/standalone_match_system"`
  (Input: a bot roster's seat) and `"engine/brains_decided_system"` (Brains: every brain decided, no
  press landed) seat it right after that engine system, on the authority, with no events).
- **Reading what a system queries**: an engine component of plain numbers is typed columns
  (`t.columns.transform()?.translation`); one with an `Option`, a list, text or a nested record
  (`GameplayTags`; `CharacterMovement`, `AbilityState`, `Spline` with the `experimental` feature) and
  every component you declare is read whole: `t.component::<CharacterMovement>()?` gives `.iter()`,
  `.get(i)` and `.of(entity)`. It is read-only (change it through its verbs or fields) and copied for
  every shown entity on every call, on WASM and native, so a component that only narrows the match
  goes in `any = [GameplayTags]`, which carries no values.
- **Change a pawn's speed** (aim, haste, carry weight) with its speed stat:
  `pawn.set_attribute(apeiron_sdk::stats::MOVE_SPEED_MULT, 0.6)?`, server only. The mover multiplies every
  mode's speed by it and the owning player's prediction does too; the movement settings are read-only to a module.
- **`#[apeiron_sdk::behavior_node(condition | action, display = "…", category = "…")]`**: a
  Behavior-palette leaf. A targeted read verb `fn(call, tree_target: Entity, <f64 / &str args>)`
  (`tree_target` is the blackboard's target, `Entity::WORLD` = none)
  answering `bool` (condition) or `apeiron_sdk::BtAction` (`walk_to`, `move_along`, `hold`,
  `succeeded`, `failed`); its args are the leaf's authored scalars / names.
- **`#[apeiron_sdk::pose_modifier(params = ["dy = 0.1 in -1..1"], display = "…")]`**: an anim-graph
  node, `Anim/Pose/Custom` with `modifier = "plugin.<module>.<name>"` (also a post-process stage
  name; `anim.graph {action:'palette'}` lists it). `fn(pose: &mut [Transform], params: &[f32]) -> Result<(), Error>`
  gets the whole LOCAL pose once per node per evaluation and the node's params (positional);
  stateless (no world, no verbs, no declared state), so it gives the same bits on WASM and native.
- **`#[apeiron_sdk::node(category = "…", contract = preserve)]`** + **`apeiron_sdk::export_nodes!(name, …)`**:
  a Loom node, `plugin.<module>.<name>` in the Loom palette, with `nodes = ["world"]` in
  `module.toml` (the editor loads it when the project opens and again after each build). `fn(geo: GeoView<'_>, …inputs, p: &MyParams) -> Result<GeoOut, Error>` (or a
  value: f32, i64, bool, Vec2, Vec3, String); params come from a `#[apeiron_sdk::node_params]`
  struct (`#[field(default = …, min = …, max = …)]`). A deformer answers `geo.edit()` with its
  positions only. Pure: params and inputs only, `apeiron_sdk::math` for sin/cos. A tool using it is
  baked at export, and a run-time cook runs the WASM build, so keep `"wasm"` in `targets`. The
  editor cooks the WASM build too unless the project turns on `loom_nodes_native`
  (`settings.set {class:'Project/GameplayModules', field:'loom_nodes_native', value:true}`): same bits, faster.
  Example: `sdk/examples/loom-node`.
- **Bots**: spawn a controller from a prefab carrying its brain, then
  `engine.seat_ai_player(name)` on it (a participant: scores, team, human respawn rule);
  `engine.remove_ai_player` logs it out.
- **Player names**: a person starts as "Player 0" (by participant id), a bot as its body or the name it
  was seated with. On the server, `player.set_player_name("Ada")` renames either, from their controller
  or pawn; the roster (`players()`), kill feeds and every client show it, also after a reconnect. An
  empty name gives the first one back.
- **`#[apeiron_sdk::verb(read, fills = "damage.modify")]`**: the verb answers a declared hook
  (`game.hooks` lists them). `damage.modify` is a chain: called on the entity taking each hit
  with `(source: Entity, amount: f64, kind: i64, tags: &str)` (`tags`: the hit's context tags,
  a comma list of canonical names such as `attack.heavy`, `""` when none), answer the new amount;
  every fill folds in turn. Another signature does not compile. A fill of a hook nobody declares, and
  any other declaration the engine refuses, is listed under the module's `problems` in `game.modules`
  and as an Error in the Message Log.
  `damage.veto` (same arguments) runs first: answer a reason (`"block"`, `"dodge"`) to negate the
  hit, which then fires `on_damage_vetoed` instead of `on_damaged`; `""` lets it through.
  A fill is asked only about targets holding every component of its `query`, so answer a hook
  per kind of entity with one verb each (`query = [Knight]`, `query = [Raider]`), the more specific
  first; never one verb with `query = [Knight, Raider]` (it matches only entities holding both).
- **`#[apeiron_sdk::hook(begin_play, ...)]`**: a system at the lifecycle flush, hearing
  `construction_script`, `begin_play`, `end_play`, `destroyed`, `possessed`, `unpossessed`,
  `enabled`, `disabled` while the entities they name still exist. Runs on the authority.
- **`#[apeiron_sdk::verb(read | write, ...)]`**: one function every door calls: a Blueprint node
  (`display`, `category`), a Rhai function, `game.verb {verb:"plugin.<module>.<name>"}`, and other
  modules. The first parameter may be the call (`&VerbCall`: `call.target`, the tick); every other
  parameter is an argument (`bool`, `i64`, `f64`, `&str` / `String`, `Entity`, `DVec3`).
  `targeted = false` drops the target pin (a targeted verb's own argument may not be called `target`); `authority = any` lets a write run on a client.
  A verb reads and writes declared state the way a system does, with the system's keys: `query =
  [Orbit]` shows it rows, typed (`call.component::<Orbit>()`, or `call.component_of::<Orbit>(e)`):
  a targeted verb sees its target's row, a `targeted = false` one every holder; `resources = [R]` /
  `call.resource::<R>()`; `writes = [Orbit]` / `call.write(e, &v)` on a shown entity or the target
  (a write adds the component it lacks) and `writes_resources` / `call.write_resource(&r)`. The
  writes land when the verb returns, before its other calls, on the authority; a read writes
  nothing. Search keywords, a presentation-only verb and latent verbs are not available to modules yet.

Scaffold any of these into an existing module, undoably: `game_module.new_component`,
`game_module.new_system`, `game_module.new_verb`; then `code.edit` writes the body. The
step-by-step walk is `ngine.recipes {name:"gameplay/rust-module-state"}`.

### State lives in declared components and resources

A module's WASM build starts each tick from a FRESH instance: statics and globals do not survive.
The native build keeps them, but the same source must behave the same on the web, after a hot
reload and on a late-joining client, so persistent state is ALWAYS a declared component or
resource. A number that must survive a level change (a campaign's progress) is a save variable:
`me.set_save_var("Campaign.Chapter", 3.0)?` / `save_var(key)`. A whole resource that must be handed
on to the next level inside one Play session (a campaign's progress, a party, an inventory carried
between maps) is declared `#[apeiron_sdk::resource(session)]` (or
`session = true` on a hand-written `[[resource]]`): a level change keeps its values, a new Play
session starts it from zero. Without `session` every level starts the resource over.

The everyday reads: `t.time()?` is game time; `t.component_of::<Knight>(ev.target)?` (or
`rows.of(e)` on a `t.component::<Knight>()?` you already hold) is one entity's component, a binary
search, never `iter().find`; `e.stop_move()?` cancels a move order (not `move_to(where it stands)`);
`every = 6` runs a system at a tenth of the tick rate; and a failure in a per-tick system is logged
with `apeiron_sdk::warn_once!` / `error_once!`, which says it once per call site instead of sixty
times a second.

### Where a system runs in multiplayer

`site = "authority"` (the default) runs only where the simulation is authoritative: the server,
single-player, editor Play. `"client"` runs on a player's machine connected to a server,
`"everywhere"` on both (an anim driver, a cosmetic effect, HUD logic), and `"predicted"` on the
server and, ahead of it, in the owning player's predictor (one replicated component written,
`memory = "tick"`). Single-player never runs the client composition, so a cosmetic system wrongly
left on the authority works in testing and is dark on every multiplayer client. On a client, read
replicated or local state only and gate any change on `me.has_authority()?`. A tick the server wrote into
replicated state is compared with `Entity::WORLD.server_tick()?`, never `t.tick` (a client's counts from its join). Whether a pawn is this
machine's own is `pawn.is_locally_controlled()?` (the primary player's pawn is
`Entity::WORLD.local_player_pawn(0)?`): gate an `everywhere` camera or HUD system on it.

### With the engine's gameplay framework, or without it

The engine's gameplay framework (pawns, player and AI controllers, the camera boom and view focus,
the stock character mover, AI brains, damage) is ONE optional layer on mechanisms you can use
directly. Two paths:

- **With it** (the default): spawn pawns, give them movement settings, read `ControlInput`, and the
  stock controller, mover, prediction and camera do the rest.
- **Without it** (your own framework, as a team replaces `GameMode` / `PlayerController` /
  `CharacterMovementComponent`): switch the engine's sets off in `module.toml`,
  `disable = ["engine.roles", "engine.movement", "engine.ai", "engine.combat"]` (an unknown name
  refuses the module by name; the Schedule panel and `sim.schedule` show each system as "switched
  off by module"), declare your own body and controller components, and write your own systems on
  them: read the declared actions (`Move`, `Look` and your own rows) and step your body with the
  physics queries. Project Settings ▸ Networking ▸ Session ▸ **Connection gets** decides what a
  joining player is given: `default_pawn` (the stock pawn), `own_body` (the game mode's pawn
  template as it is, with only input and replication added) or `controller_only` (no body: the
  connection's controller carries its input, for an RTS commander or a card player). The input
  router delivers each connection's input to that entity on the server, and a `site = "predicted"`
  system predicts your replicated state ahead of the server on the owning client.

  **Build the connection's body, and its input, yourself** (`own_body`):

  ```rust
  /// The whole state of a player's craft.
  #[apeiron_sdk::component]
  pub struct Craft {
      /// Where it is, in world metres.
      pub position: DVec3,
      /// Its heading, in radians about +Y (0 faces +Z, its front).
      pub yaw: f32,
  }

  /// A joining player's body: the target is the player's controller, the arguments the chosen start.
  #[apeiron_sdk::verb(write, fills = "game_mode.spawn_own_body", writes = [Craft])]
  pub fn build_craft(call: &VerbCall, x: f64, y: f64, z: f64, look_yaw: f64) -> Result<Entity, apeiron_sdk::Error> {
      let craft = apeiron_sdk::spawn_at("Craft", x, y, z)?;
      call.write(craft, &Craft { position: DVec3::new(x, y, z), yaw: look_yaw as f32 })?;
      Ok(craft)
  }

  /// What this player's connection sends each step: the target is the craft it owns.
  #[apeiron_sdk::connection_input(query = [Craft])]
  pub fn steer(call: &VerbCall) -> Result<ConnectionInput, apeiron_sdk::Error> {
      let yaw = call.component_of::<Craft>(call.target)?.map_or(0.0, |c| f64::from(c.yaw));
      let mut input = ProducedInput::new();
      input.add_move(call.target.action_vector("Move")?, MoveFrame::Camera).hold("Jump", call.target.is_action_pressed("Jump")?);
      Ok(ConnectionInput::new(input).look(yaw, 0.0))
  }

  /// The craft's mover: on the server, and ahead of it on the machine of the player who owns it.
  #[apeiron_sdk::system(query = [Craft], writes = [Craft], site = predicted, pose = [position, yaw])]
  pub fn fly(t: &Tick) -> Result<(), Error> {
      const SPEED: f64 = 12.0; // metres per second
      for (e, mut craft) in t.component::<Craft>()?.iter() {
          let go = e.action_vector("Move")?; // a world direction: x, and z in its y
          craft.position.x += go.x * SPEED * t.dt;
          craft.position.z += go.y * SPEED * t.dt;
          t.write(e, &craft)?;
      }
      Ok(())
  }
  ```

  **The body** answers the hook `game_mode.spawn_own_body`. The prefab must be marked Spawnable.
  The engine adds the input, the authority and the replication, and possesses it. Not answered =
  the game mode's pawn template as it is. A verb with other arguments or another return is refused
  by name when the module loads; a verb that answers no live entity falls back to the template, and
  without one the player waits with the reason in the server's log.

  **The input** (`#[apeiron_sdk::connection_input]`) replaces the stock controller's record on that
  player's machine: the move and the declared actions, the look, the up/down axis. It runs once per
  predicted step, is predicted locally and sent to the server. Inside it the target's
  `action_vector` / `is_action_pressed` read the player's device; in every other system, on every
  peer, they read what it sent (`Move` then is a WORLD direction, x and z in its x and y;
  `control_rotation()` is the look), so `hold` each action your rules read. It is a read verb: keep a
  mouse look you accumulate in a resource that a `site = client` system writes. One per player; a
  second module's is refused by name.

  **The mover** is a `site = predicted` system with `pose = [position, yaw]`: the two fields of the
  component it writes that are the body's place (a `DVec3` or `Vec3`) and facing (an `f32` yaw in
  radians, or a `Quat`). The server writes the entity's `Transform` from them after each run; the
  owning player's machine runs the same system ahead of the server, draws the body at the result and
  replays it from the server's value. The component is the truth: set it in the build verb, teleport
  by writing it, and read it rather than `Transform` in the system. Keep every value the next step
  needs (velocity, a boost timer) in that one component, without `quantize`. The prefab has no
  `CharacterMovement` and no dynamic rigid body, and is not a child of another entity. A raycast in
  the system meets the level's static collision on the player's machine, not other bodies. A wrong
  field name or type is refused by name when the module loads.

  The reference game for this path is the `own-framework` sample in the
  engine source.
