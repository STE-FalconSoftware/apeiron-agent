# Troubleshooting, and sharing an editor

## Symptom → cause

| Symptom | Cause / fix |
|---|---|
| `no editor listening on 127.0.0.1:8731` | not running, or launched without the agent door. → `driver.py launch` |
| Ops answer `not_entitled` | the editor is not signed in to an Apeiron account. → "Sign in" in SKILL.md |
| Ops "succeed" but nothing renders | the **launcher** is open, not a project. `status` says so. → `project.open` / `project.start_empty` |
| Editor launched with `NGINE_PROJECT` answers, but the scene is empty | the project is still **opening**: the window and the agent door come up first and the load runs behind a load screen. `project.info` says `state: "opening"`; wait for `"open"` before editing. A failed open shows the Launcher and its reason in `ui.messages`. |
| `unknown arg key 'X' — accepted keys: …` | strict keys. → `describe <op>` |
| A screenshot shows a scene you did not build | you are driving someone else's editor. `launch` REUSES whatever is on the port. `status` prints a `CONCURRENT DRIVERS` line. → `launch --auto-port` for your own |
| Screenshot is a stale or foreign framing | another client moved the shared viewport camera. Pass the pose to the capture — `scene.screenshot {viewpoint:{position,target,fov}}` renders it in your own view, settled ones too (see conventions.md, "A plate that must be reproducible") |
| A file you asked an op to write is not where you said | relative output paths land in the capture folder; paths outside the allowed roots are refused naming `NGINE_MCP_WRITE_ROOTS` (conventions.md, "Output paths are confined") |
| A "new" project contains the old scene | `project.new` ADOPTS the current scene as its main level. For an empty one call `project.start_empty` first, or empty the open level with `level.clear {}` (one undo step; keeps sun, sky and post volume by default) |
| A Loom/procedural instance shows nothing | it may have cooked EMPTY (a spline-driven def with no curve bound, a drape with no terrain): `loom.cook_status` says `EMPTY COOK`. Dry-run a graph spec with `worldgraph.dryrun` before `worldgraph.author` installs it |
| Every query returns nothing, plausibly | **check the editor is alive.** A dead door returns empty-looking results that read exactly like "no such feature". Pair any negative with `ping` and one control query that must hit (`find "screenshot"`) |
| `the GPU DEVICE IS LOST` | real and terminal for this process. Every capture from here is refused at once (`precondition.device_lost`) while other ops keep answering normally. The editor has ALREADY written a recovery snapshot of the open level, so there is nothing to save → `editor.restart {}` (hands over to a fresh editor), then `session.recover` in the new one. Do not keep driving the old one |
| Editor vanished, no error | read the log path `launch` printed. An orderly shutdown ends with a pipeline-cache save line; anything else is a crash worth reporting |

## A web game that does not start (or misbehaves) in a browser

Every exported web game carries its own diagnostic bundle: one JSON file with the engine's full log
(kept even when the engine stalled or crashed), the loading phases and status lines, whether and when
the game was shown, any fatal error, a once-a-second sample of the boot step and graphics call the
engine was in, every file the game fetched (URL, status, size, time), page errors, and the device and
browser facts. Ways to get it:

- the **Save diagnostics** button on a stalled loading screen and on every error screen (on a phone it
  opens the share sheet);
- add `?diag` (or `&diag`) to the game's URL for a button that stays after the game shows;
- from a script or an agent driving the page: `window.apeironDiagnostics()` returns it as an object.

Read `verdict` first, then the end of `engineLog` and `samples` (a `step` that stops changing with
the same `call` means the engine is stuck inside that graphics call).

## Concurrency

There is no single-driver lock. Every connection can mutate the same undo stack, and the viewport
camera is **shared global state**. `status` prints a `CONCURRENT DRIVERS` line when another client
is connected, and stays silent when you are alone. If you are sharing:

- pass the viewpoint to the capture (`scene.screenshot {viewpoint}`) instead of moving the shared
  camera — two separate calls can always be interleaved by another client, or
- skip visuals and verify numerically (`scene.bounds`, `scene.raycast`).

Undo is per conversation: `edit.undo` reverts only YOUR newest edit. Every `driver.py` invocation
against one running editor is ONE conversation (the session id is kept per port), so `call
edit.undo` undoes an earlier call's edit. Two agents sharing one port export different
`NGINE_MCP_SESSION` values (32-64 characters of letters, digits, `_`, `-`) to stay apart; `NGINE_MCP_CLIENT_NAME` sets the name Window ▸ Agents
shows. A `request_id` reused across calls replays the first reply — use a fresh one per write.

Assume a human with the editor open is another driver.

## The Claude Code plugin

| Symptom | Cause / fix |
|---|---|
| Band says **editor not connected** while the editor runs | The band reads the editor with `ngine mcp bridge --status` (one JSON line from the editor door's `GET /status`; no tool call, never starts an editor) every few seconds; give it ten seconds. A read that fails (a loaded machine, an editor with no free connection) is simply read again. If it stays, run `ngine mcp bridge --status` (or `--context`) in the session's folder: it prints which editor the plugin's bridge picks. "not running" there while an editor is open means the bridge picks a different one (several editors open and none has this folder's project) — open the project in the editor, or close the extra editors. `/apeiron:status` checks every link. |
| A call answers "the editor is alive but this call has not finished after N s" | The bridge's whole-call deadline (`NGINE_BRIDGE_CALL_DEADLINE_SECS`, default 600 s, under the client's own 30-minute limit). The op is probably still running in the editor: do not repeat it; read `editor.context` / `agents.list`, and retry with the same `request_id` if you need its result. Captures and other frame-stepped jobs run while the editor window is minimised or covered; `profiler.ab` ends itself after its wall budget plus a minute. Calls made while one is held are served at once on a second connection, so `editor.context` still answers. |
| Two servers named `ngine` in `/mcp` (tools `mcp__ngine__*` and `mcp__plugin_apeiron_ngine__*`) | A project or user `.mcp.json` registers the bridge a second time, often pinned to an old local build with auto-launch. Keep ONE source: the plugin's server. Add `ngine` to `disabledMcpjsonServers` in the project's `.claude/settings.local.json` (the engine writes a deleted `.mcp.json` entry back); remove a user entry with `claude mcp remove ngine --scope user`. Then restart Claude Code. The plugin's band, Undo turn and `/apeiron:editor` only ever use the plugin's own server; the agent may still call the other one if it is listed, and that one can start a stale editor. |
| An op the docs name is "no tool" / unknown, or a tool result ends with `EDITOR BUILD: ... is STALE` | The op is newer than the editor you are running. Update the engine (Help > Check for Updates), `editor.quit`, relaunch and call again; `ngine.search {query}` finds the ops your editor actually has. |
| After `editor.quit` the next call says the editor is not running | The plugin's bridge starts the editor again on the next call that needs one, once the editor it started has exited. It does NOT restart one that exited before its agent door ever opened (a crash on start: the reply says so, with the exit code), nor one that is still running with its door closed; the reply names which case it is. |
| `/apeiron:editor` | A skill, so every host lists it; where the plugin's live mod runs, the mod answers it at once (no model turn). It may start the editor for this folder's project when none runs — that is what asking for it means. |
| The only `ngine` tool is `engine_unavailable`, or the band says `ngine` is not on PATH | No engine was found. Install it from https://www.apeironengine.com/download (it puts `ngine` on PATH), then `/mcp` > `ngine` > Reconnect, or restart Claude Code. |
