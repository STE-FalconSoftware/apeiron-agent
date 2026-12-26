# Refusals, Play and asset editors

## Refusals that are by design — do not look for a way around them

- `[refusal:human_only]` — a setting that spends money, raises a spend cap or redirects a credential
  (Meshy `test_mode` / `credit_budget`, the AI assistant's provider/endpoint/budgets). A person changes it
  in the window the reply names; ask them. `plugin.budget_status` shows the spend over the last rolling 24 hours (it survives an editor restart), and
  `plugin.budget_set {credits, unit}` can only LOWER what may be spent. Each run-time plugin spends its own unit
  (`unit:'meshy credits'`; `plugin.budget_status` lists them).
- `[refusal:spend.budget]` in a generation reply — nothing was sent and nothing was spent.
- `rate_limited` (with `retry_after_ms`) — back off; put bulk work in one `ngine.batch`.
- `precondition` with `details.kind: busy` (and `retry_after_ms`) — someone else holds the target right now
  (a person is dragging it); nothing ran: wait that long and send the same call again.
- `internal` — an engine bug, not your call: do not retry or work around it; tell your human the message.
  `timeout` (`details.waited_ms`) — read the state (the work may still finish), then retry. `upstream`
  (`details.source`) — a server or child process outside the editor failed: check that service.
- `needs_approval` (with `details.ticket`) — the op runs code, deletes files, publishes or changes the
  editor, so a person must click Allow on the editor's card (or in your client's dialog). Nothing ran. Tell
  them, wait with `tasks.wait {ticket, timeout_s:90}` (or read `editor.door_policy {ticket}`), and repeat the SAME call once it says `allowed`; `denied` means stop.
- `[refusal:read_policy]` — a path under a credential store (`~/.ssh`, `~/.aws`, a browser profile, the engine's own `*.token` files, …) or a Windows network (UNC) path is not readable.
- `CONFLICT: … UNSAVED changes` from `project.open` / `project.start_empty` — `level.save` first, or pass
  `resolution:'open'` (discard) / `'keep'`.
- `code: precondition.device_lost` from a capture — the GPU device is gone; verify numerically, then
  `editor.restart {}` and `session.recover` in the new editor (the recovery snapshot is already written).

To make your own work checkable, read back what you wrote before saying you are done (a screenshot, an
`image.diff` against the previous shot, or the op's own read twin); `asset.upload` puts an image's bytes into the
reference inbox so `lookdev.score {reference:"inbox:<name>"}` can measure against it.

## Play mode

- `game.play` / `game.pause` / `game.stop`. Play runs on a duplicate of the level (entity ids are
  preserved); `game.stop` drops it and the authored level returns untouched (its reply proves it).
- **Entering Play is not the same as advancing the simulation.** `game.step {ticks:N}` advances
  exactly N fixed steps — that is what makes play-testing deterministic and repeatable.
- **`game.stop` keeps source edits made during Play and discards value edits.** Scripts, graphs, materials
  and effects stay, each as its own undo step; transforms, component values and spawns go with the Play
  copy. Each reply says which, and `game.stop` names what it kept or could not keep. Set values you intend
  to keep in Edit mode. To keep a value the GAME produced (props that fell into place), list it with
  `game.keep_changes {entities}` while Play runs, hold it with `{action:"keep"}`, then `game.stop`.
- **Test one spot:** `game.play {start_position:[x,y,z]}`, or `{start_at:"current_camera"}`, starts the
  player there instead of at a Player Start.
- Drive input headlessly with `input.action` (hold/release a logical button) and `game.look`
  (turn the camera). `input.state` reads back what the simulation believes is held.
- **Multiplayer.** `game.play {mode:"listen_server", clients:3}` hosts the real server loop with
  this editor as client 1; add `client_windows:true` for the other players as their own game
  windows (one process per window). The session is joinable by other processes at the
  address `net.state` prints. `net.emulation {profile:"bad"}` (or `"average"`, `"off"`) simulates
  a bad connection so prediction and lag can be felt.

## Asset editors — one tab per asset

Every asset opens in its OWN editor, a major tab named for the asset (a material, a texture graph,
a Loom, a Blueprint…), docked beside the Level by default. Opening an asset that already has an
editor FOCUSES it instead of opening a second one.

- `asset.open {id}` is exactly the Content Browser double-click, for every kind; the reply says which
  editor opened and where it lives. Opening never changes the level; `asset.apply {id, entity?}`
  applies a tile to an entity and `prefab.instantiate {source}` places a prefab.
- `ui.list_editors` reads what is open (and which one is on screen); `asset.focus {id}` /
  `asset.close {id}` act on one of them by the asset's name or id.
- `graph.*` / `material.*` / `loom.*` ops act on the editor **in front** — `asset.focus` the one you
  mean before editing. The Level's own graph is its "Level Loom" tab (`ui.open_panel {name:'level'}`).
- `ui.screenshot {editor:"<asset name>"}` captures an editor wherever it lives (its own window when
  torn off); a docked editor behind another tab must be focused first.
- `asset.save {id}` saves THAT asset only (the reply lists the files written); `asset.save
  {id:'all'}` is Save All. A `*` on a tab — `dirty` in `ui.list_editors` — means unsaved since the
  last save. Closing an editor keeps its edits in memory: `editor.quit` refuses and names every
  unsaved asset until you save or pass `discard_changes:true`.
- `ui.reset_layout {}` restores the on-screen editor's default panels. Inside an asset editor,
  `ui.open_panel` docks that editor's own tabs and the project-wide ones (Content Browser, Output
  Log) — a Level panel such as the Outliner brings the Level to the front instead.
