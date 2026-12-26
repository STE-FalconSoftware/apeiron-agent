# Playtest your game with an agent (the agent door)

An agent can play, inspect and operate a running Apeiron game with no screen pixels, no window
focus and no game-side code. This is the loop that was proven on a real multiplayer shooter
(2026-09-29): start the game from the menu, get a bot into the crosshair, fire, and watch the
bot's pawn go away in the player list — all through MCP.

## 1. Export with the door, launch at a tier

`ngine export --agent-door=drive` (or `project.export {agent_door}`, or the Export dialog's
**Agent door** row) builds the player with the door and adds a `run.bat`/`run.sh` that opens it at
that tier — the only exported bundle that still has a launcher script. Tiers:
`observe` (read-only; QA), `drive` (input, camera, travel, commands). **Shipping refuses any door**;
Test allows `observe` (compiled in as the ceiling: the build cannot be relaunched as Drive);
Development allows all. Off is not in the game at all.

The installed engine carries the door builds, so this works with no Rust toolchain: an export copies a
prebuilt player template, chosen by the build configuration (`player-templates/<kind>/<config>/<flavour>/`).
A door export takes the **Development** (Drive) or **Test** (Observe) template, on every target including
web and the Linux dedicated server; with the door off, web and server stage **Shipping**, which has no
door code at all. A project that hosts through the relay is staged from the `relay` flavour of the same
configuration, so the door and the relay can combine.

## 2. Attach

`ngine mcp connect --game` (a dedicated server: add `--server`) speaks MCP on stdio, so register it
once: `claude mcp add game -- ngine mcp connect --game`. Loopback only, a per-run token, found
automatically.

No MCP client? The package carries a stdlib-only client beside this skill, `scripts/gamedoor.py` (Python
3, no `pip install`), which reads the same token file: `python scripts/gamedoor.py list`,
`call game.players`, `call input.action '{"action":"Move","value":[0,1]}'`, `shot out.png`, and
`script steps.json` (a list of ops, or a scenario's `steps`). Add `--server` for a dedicated server. Exit
code 0 means every call was ok, 1 a refusal, 2 could not connect.

Replies follow the editor door's contract: the text block, plus `structuredContent` (the reply object,
shaped by the op's `outputSchema` in `tools/list`). A refusal carries `structuredContent.error`
`{code, message, fix?, details?}`: branch on `code` (`unknown_op`, `unknown_arg`, `missing_arg`,
`bad_type`, `confinement` for a tier the door does not run at, `capability_absent` for a service this
host lacks or an engine module this build lacks (the message names it), `not_found`, `precondition`, ...). A bad value (`{"down":"false"}`, a number out of its
range) is checked against the op's schema before anything runs, and `fix` is the corrected call: send
it as it is.

### A web build (the game in a browser tab)

A tab cannot listen, so a web dev/QA build reaches the SAME ops through a local bridge,
`ngine-mcp-bridge --serve` (it ships beside the editor; nothing is hosted), or a same-origin `postMessage`
port for in-page test drivers. Export the web target with the door
(`ngine export --agent-door=drive`, or the Export dialog's Agent door row) and serve the bundle; open
the game with `?agent_door=drive` — the tab prints a token for THIS page load in the browser console
and the in-game console (~), plus the commands with it filled in:

```bash
claude mcp remove apeiron-game -s user
claude mcp add --scope user apeiron-game -- ngine mcp bridge --serve 127.0.0.1:8792 --pair <token>
```

The token changes on every reload (re-run the `add`), or hand it to the client, which starts the bridge
itself: `python scripts/gamedoor.py --web <token> list`. Chrome asks once to allow the page to reach the
local network; Safari blocks `ws://127.0.0.1` from an https page; a cloud agent cannot reach the tab. A published web game has no door at all; a
`?agent_door=` on it does nothing. `game.screenshot` works on the web door (the browser reads the frame
back asynchronously, so the answer takes a frame or two; saving to a `path` is native-only) — `gui.tree`,
`world.query` and `events.tail` remain the cheap way to see the game.

## 3. The loop

| Want | Op |
|---|---|
| What is this? | `game.info`, `agent.commands` (lists every op, its tier, its args) |
| Get past the menu | `gui.tree` lists the menu's rows (`menu.widgets`); `gui.click {widget:"Play Solo"}` presses one by name or label |
| Match + players | `game.match`, `game.players` (entity, player_id, client, local, name, bot, team, ping_ms, has_pawn; the editor door answers the same rows); scores, kills and deaths are your game's own state |
| Look at it | `game.screenshot` (an image the model can see; in the editor it waits for a frame rendered after the call, and refuses with `precondition.stale_frame` when none comes); `{path}` also saves it: relative lands in the project's captures folder (a shipped game: `<Saved>/Captures`), absolute only inside the captures folder (the game door is Observe-tier, so it cannot write elsewhere in the project); the name must end in `.png` |
| Does a still frame shimmer? | `render.temporal_noise {frames?, settle_frames?, band?}` pauses the sim, settles, scores 16 consecutive frames: `score` /255, `p99`, `hot_pct`, `pct_8` / `pct_32`, heat map as the image. `render.flicker_stats` reads the flicker tap. Both are the editor op's body and fields; they refuse while `render.pin_noise` / `freeze_time` is on |
| Which pass flickers? | `render.flicker_attribution {only?, sim?}` switches one pass off or over at a time (aa, gi, ao, reflections, shadows, volumetrics, motion…), restores each, and answers the table, the cause (only when one row removes most of it), the worst entities and a sheet of heat maps |
| Which buffer crawls? | `render.buffer_stability {buffers?, category?, frames?, interval_frames?, settle_frames?, mover_px?}` pauses the sim, shows each debug tap, captures a spaced burst and scores only the static pixels: `range_8` / `range_24` / `mean_std` per tap (`label_changed` for label taps), ranked, with a sheet of heat maps; the shown buffer comes back |
| Move / fire | `input.action {action:"Move", value:[0,1]}` (`[0,0]` stops), `Jump`, `Run`, the project's `Fire` (the First Person template declares it), …; an axis action takes `{action:"Move", value:[x,y]}` |
| Does it pause on Alt-Tab? | `input.inject_focus {focused:false}` acts as the window losing focus: held keys are released, the game hears `FocusLost` (Rhai `on_host_event`, Blueprint `Event/OnHostEvent`) and keeps running unless its own code pauses; `{focused:true}` gives it back |
| Deterministic window | `time.pause`, then `time.step {ticks:60}` (replies with the tick, the sim hash and `timing`: the stepped ticks' tick_ms min/p50/p95/max and the costliest systems); `time.scale {scale:0.5}` for slow motion. A level travel while paused stays paused at the new level's tick 0 |
| See a run in one picture | `time.pause`, then `time.step {ticks:180, inputs:[…], capture:{format:"sheet", every:24, path:"fall.png"}}` on an exported Development game with a window: the step's normal reply plus one image, a tile at the start and every 24 ticks, each captioned `+<ticks in> T<sim tick>` (at most 12 tiles; leave `every` out to spread them; `tile` 256..=1024 px, `settle` = frames drawn before each picture, default 4). Same ticks and same sim hash as without `capture`. It shows the captured ticks, not the motion between them. No video and no `events` here (the editor's `game.step {capture}` has both); a headless run refuses; in a browser leave `path` out, the sheet is in the reply |
| Reproducible start | launch the player with `--paused` (or `NGINE_START_PAUSED=1`; `?paused` on the web): Play holds at tick 0 until `time.step` / `time.pause {paused:false}`. Add `--headless` (or `NGINE_HEADLESS=1`) for no window and no GPU: the sim and this door run, screenshot ops refuse. End it with `game.quit` (queued saves flushed, exit code 0), never a kill by process id |
| How heavy is a tick? | `time.stats` (first call arms it): the rolling per-tick sim cost, p50/p95 per system, and `sim_catch_up.real_time_ratio` (0.25 = the game runs at a quarter speed, shedding ticks); `game.profile` is the frame's CPU/GPU split (a Development player arms its profilers on the first call, `armed_now:true`, so call it twice) |
| Is my module healthy? | `game.modules`: per module running / PARKED (and why), calls, fuel last and peak against the limit, reply bytes last and peak, refused writes and verbs, `problems` (what the module declares and the engine refused: a verb, a hook fill, a behaviour leaf), and per system how many entities its last call was shown (`matched`, `ever_matched`: false = the query never found one), call-time p50/p95 and how often it returned an error (`failed`, `last_error`). Its `engine_modules` lists the engine modules this build carries (navigation, ai, abilities, ...) |
| My module stopped | `game.modules` says why (a panic: its message and source line). Remove the cause in the world, then `game.restart_module {name}` runs the same code again from its load state (startup systems too) with the world kept; to change the code, rebuild the module instead |
| Menus by widget, not pixels | `gui.tree` (every widget's id, name, text, activatable; `{sources:true}` adds every source a binding can name, `{stats:true}` the bind-cache and glyph-atlas counters), then `gui.click {widget:"Play"}` |
| Does the menu fit every screen? | `gui.check {sizes:[[1920,1080],[1280,720],[390,844]]}`: text cut off, widgets past the screen, controls that overlap or are covered, each with the widget and by how many pixels; no picture needed. Open each menu first: it checks what is showing. Guard it with `{"kind":"door", "call":"gui.check", "args":{"sizes":[[1280,720]]}, "path":"/problems", "op":"==", "value":0}` |
| Is that body intact? | `pose.check {name}`: `gap_m` + `gap_joint` (0 on an intact body, metres when a limb is stretched), `lowest_height_m` (negative = under the floor), `move_m` over `move_ticks` since the last check (a teleport). No limits built in: compare yourself, or guard a whole scenario with `{"kind":"door", "call":"pose.check", "args":{"name":"Hero"}, "path":"/gap_m", "op":"<", "value":0.05, "during":"always"}` |
| Find things | `world.query {component, name, tag, position:[x,y,z], radius}`; `detail:"draw"` adds mesh, triangles, materials, bounds, hidden (diff Play against an export) |
| What just happened? | `events.tail {since, category, entity?}` — the visual log (AI decisions, hits, your own `vlog!(entity, "category", ...)` lines); page with `next` |
| Aim | `input.aim_at {player:"Bot 1"}` (name or player_id), `input.look {yaw_deg,pitch_deg}` |
| Read any component | `world.entity {name}` → `world.field {index, component, path}` |
| Call the game's own verbs | `game.verbs` (the signature table; `{verb:"plugin.<module>."}` for whole rows), `game.verb {verb, entity?, args?}` — typed, the editor's contract; a read at observe, a write at drive (section 4) |
| Why did that happen? | `logs.tail {lines, contains:"nav"}` |
| Bots stand still / walk into walls | `ai.brains` (per bot: behavior, active waypoint, goal, ROUTE outcome/blocked/stuck, next corners), then `nav.query {point}` / `{from,to}` (is it walkable? what route would it take? add `{name}` to ask as that bot, through its NavFilter) |
| Cheats / debug | `console.list`, `console.run {command:"refill"}` — the game's own commands and console variables (`bot_count 8`); `debugger.overlay {on:true}` shows the gameplay debugger |
| Game-specific facts | the game's registered commands, e.g. `arena.stats` |
| Trigger scripted behaviour | `game.event {name, args}` → your Blueprint `Event/OnNetEvent` / Rhai `on_net_event(name, args)`; read the answer back with `game.vars` |
| Events and timers | `game.channels` (who listens on which channel, pending messages), `game.timers` (every running timer and its time left) |
| Abilities / StateTree AI | `ability.runs`, `ability.activate`, `ability.send_event {tag}`, `ability.owner` / `ability.make_owner` (abilities on the participant, cast at its body); `statetree.state` (active path per brain), `statetree.affordances`, `statetree.send_event {tag}` |
| Placement (builders) | `placement.check {rules, at, yaw_deg?, draw?}`: does a `PlacementRules` row's footprint fit here, with every failed rule and where; `ai.brains` rows say `bodiless` for a director / commander mind |
| Step through game logic | `debugger.break_set` / `break_list` / `break_clear`, `debugger.continue` / `step`, `debugger.stack`, `debugger.watch` |
| Determinism | `time.seed`, `world.sim_hash` |
| Anything else | `agent.commands` is the full list for THIS build, with tiers and args |

Aim, then fire in **short bursts** and re-aim every time: targets move, and one `aim_at` is a
snapshot. A bounded loop (aim → 6-frame `Fire` → `game.players`, watching the bot's `has_pawn`) killed a bot in seconds.

## 4. Give your game its own ops

A game op for an agent is a gameplay **verb** in your module (`ngine new-module`, built by
`ngine module-build`; no engine source needed). One `#[apeiron_sdk::verb]` declaration is a Blueprint
node, a Rhai function, a console command and an agent op:

```rust
/// How many enemies are still standing (a read: answers, changes nothing, runs on every peer).
#[apeiron_sdk::verb(read, targeted = false, category = "MyGame")]
pub fn enemies_left() -> Result<i64, Error> {
    Entity::WORLD.tagged_count("Enemy")
}

/// Refill the target's health (a write: runs on the authority, applied after it returns).
#[apeiron_sdk::verb(write, category = "MyGame")]
pub fn refill(call: &VerbCall) -> Result<(), Error> {
    let max = call.target.attribute("max_health")?;
    call.target.set_attribute("health", max)
}
```

Its row is `plugin.<module>.<name>` (`plugin.arena.refill` for a module named `arena`). Reach it:

| Where | How |
|---|---|
| The editor, in Play (the editor's MCP) | `game.verb {verb:"plugin.arena.refill", entity:<token>}`; a read answers in the reply |
| An exported build (the game door) | the same op, the same contract: `game.verbs {verb:"plugin.arena."}` lists the rows, `game.verb {verb:"plugin.arena.enemies_left"}` answers the typed value at `observe`, and `game.verb {verb:"plugin.arena.refill", entity:<token, index or unique name>}` needs `drive` (a write). A refusal starts with its code: `not_found`, `missing_arg`, `bad_type`, `precondition`. Every verb is also a console command under its short (Rhai) name (`console.run {command:"refill #<token>"}`, Drive, text) |
| A scenario assert | a `door` assert on `game.verb`'s reply (`result`), or on `game.vars` when the verb sets a save variable |

A verb that returns `Err` is refused with your message, and none of its calls apply. A verb reads
and writes your module's declared components and resources the way a system does (`query`,
`writes`, `resources`, `writes_resources` on the attribute; `call.component_of::<C>(e)`,
`call.write(e, &c)`): the shooter sample's `Modules/match-modes` verbs set the mode and its rules
that way. Cheats belong in verbs too (`refill`, `give_ammo`): the SDK has no separate
console-command or door-command registration.

## Pitfalls that cost time

- The game redraws on demand: the door wakes the loop for you, but the **first** call after launch
  can take a few seconds while the game boots (the door opens on frame 1).
- `input.*` is the local player. On a dedicated server use `server.*` ops (`server.health`,
  `server.metrics`, `server.players`, `server.kick`) — the server has no local player.
- If bots or AI stand still, read `ai.brains` first (a plan outcome of `GoalOffMesh` on an open floor
  means the navmesh is wrong, not the bot), then `nav.query` to check a point or a route, then
  `logs.tail {contains:"nav"}`. This order found three real defects in one session.
- The door reports what the world says; a green `game.players` row is evidence the game logic ran,
  not that it *looks* right — take a `game.screenshot` for that.

## 5. Turn a session into a test

Save it with `qa.save_scenario {name, steps, asserts?}`: it writes `Content/tests/<name>.ngtest` (the folder the
runner reads), validated by the runner's own parser and undoable, with the open level's saved file as the world
(save the level first). Never hand-write the file. In the editor the same form is Test Runner ▸ New Scenario.
The same ops are a scenario file's `steps` (`Content/tests/<name>.ngtest`): `{ "op": "input.action", "args": {...} }`,
`{ "op": "time.step", "args": { "ticks": 60 } }`, inline `{ "assert": {...} }`, and final `asserts` — a
`door` assert reads any op's reply by JSON pointer (`{ "kind": "door", "call": "game.vars", "path": "/vars/won",
"equals": true }`), which is how a Rust command, a Blueprint or a Rhai script asserts. A `field` assert reads one component
field and compares it with a number, `true` / `false`, or a text (`==`, `!=`, `contains`), an enum by its case
name: `{ "kind": "field", "entity": "Gate", "component": "Door", "path": "state", "value": "Open" }`, so test a
prompt or a phase as the player reads it, with no number added for the test. An assert in `asserts` is read once, after
the run: add `"during": "always"` to read it after every tick, or `"during": "eventually", "ticks": [1, 120]` to
give it a time to come true. Watch what must never happen (health below zero, a hero under the floor, two hands apart):
the report names the worst tick, and a fault that heals itself before the end is still a failure. Run it headless
(`ngine test` in the project, JUnit with `--junit`), in the editor (`qa.run_tests {host:"pie"}` or the Test Runner
window), or in the game you exported (below). A headless or editor failure
writes a repro bundle (scenario, per-step sim-hash trail, events, logs, `.ngreplay`, and a copy of
each game module the run loaded with its content hash); `ngine test --replay <bundle>` proves it
fails the same way again, and warns, naming both hashes, when the module it runs is not the one
that failed. Headless runs from every door load your `Modules/`. A module system that returns an error fails the
scenario with its name and reason on every host; when the test provokes it on purpose, list it in the file:
`"expect_failures": ["my_system"]`.

Your game may open another level and save and load inside a scenario, from its own code or a step
(`game.travel {level}`; `game.verb` with `engine.save_game` / `engine.load_game {slot}`): the steps after it run on
the new level. Save slots live for the run only, and a run starts with none. A request a scenario cannot
answer (a replay, leaving a session, a player setting) fails the step and names the request.

Characters keep their rig in a headless run, whether placed as a prefab, spawned mid-run or written inline, so
ragdolls, montages, root motion and sockets are testable: step `game.verb` `engine.ragdoll` on the character, step
120 ticks, then assert a bone's place with a `door` assert on `engine.socket_location` (`"path": "/result/y"`). A
placed character whose skeleton, mesh, clip or anim graph is missing is refused by name; a prefab spawned without
one fails the run with a `rig` row. A rig that a Blueprint class gives its instances is checked the same way.

A headless run opens the level as the dedicated server does: Level Instances are expanded, so you can assert on
the entities inside them. An instance whose level cannot be read refuses the scenario, naming both. Content folders
the project mounts over its own (`content.mount` with a priority above 0) are read too, and
so are the content packs a template declares; one that is gone refuses the scenario by name.

**Find what no script tried.** `ngine test <scenario> --explore <minutes> --seed <n>` plays the scenario's steps,
then presses the game's declared input actions at random. Give the scenario an `"during": "always"` assert for what
must hold (above the floor, inside the level, health in range): the first break is cut down to its shortest input
and written as a `.ngtest` to replay and keep.

**Test the build you ship to testers.** `ngine export <project> --configuration development`, then
`ngine test --exported <bundle> <project>/Content/tests` starts the exported game once per scenario, plays the
file on the level it names under `world` (one the bundle lacks is refused) with its real renderer, and prints the verdict (`--junit FILE`, `--filter S`;
`--out DIR` keeps each run's `report.json`, `final.png` and `game.log`). It needs a window and a GPU, not
the agent door and no engine source. Every Development and Test player can do this; a Shipping one is refused.
The game runs for two seconds before the scenario pauses it, so assert outcomes, not a `sim_hash`. A file the
export left out that the game warns about by name is a failed check with the reason. Add `--compare` to play each
scenario headless too and get one table of both: a check that holds on only one of them fails. A scenario
that carries its own world inline is skipped: it does not test a level of this game. A web export (Development, with
the door) plays one from its address: `?playtest=<file beside the page>`, verdict in
`globalThis.__ngine_playtest`.
