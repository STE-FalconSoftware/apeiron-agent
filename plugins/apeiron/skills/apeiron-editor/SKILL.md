---
name: apeiron-editor
description: Launch and drive the Apeiron Engine editor as an agent — start it with its JSON-RPC agent door open, then call ops, inspect the scene, enter Play, and take screenshots through the bundled driver script. Use when asked to run/start/launch the Apeiron editor, build or place something in a scene, screenshot or look at a scene, test gameplay, reproduce an editor bug, or verify that a change works in the real running app.
license: MIT OR Apache-2.0
compatibility: Requires the Apeiron Engine editor — the `app-native` executable, located via $NGINE_EDITOR, the `ngine where` resolver, $NGINE_HOME / $NGINE_ENGINES, or PATH. Needs Python 3 with the standard library only (no pip install). Does not need an engine source checkout, a Rust toolchain, or network access.
---

# Drive the Apeiron Engine editor

Use these tools to edit and inspect an open project. Leave unsupported gestures
to the person. Keep credentials and pairing codes out of chat, screenshots and
logs. Ask before installing software, opening a different project, switching
modes or overwriting work.

## Connect

- **Installed editor:** Use the Apeiron Claude Code plugin or register the installed
  client via `ngine mcp install --client <name>`. Keep one registration per editor.
  Restart the client after registration. If an editor is already open, identify it
  with `ngine mcp list`.
- **Web editor:** Follow the [browser pairing guide](https://engine.apeironengine.com/agents.md).
  Ask the person to open Help ▸ Connect Agents ▸ Connect and run the displayed commands
  on the same computer. The client uses the installed bridge. Restart the MCP client afterward.
  Have the person allow the local network prompt where required. Keep the tab active.
  The door descriptor is `<editor url>/.well-known/apeiron-agent.json`. What does not work, by
  design: a **cloud agent** (one not on this computer) cannot reach the web editor, as nothing
  is hosted; **Chrome** and Edge ask once to reach the local network (the person clicks Allow);
  **Safari** blocks the local connection, so use the installed editor there. The page's
  `devtools` door (`window.ngine.call`) needs no bridge.
- **No editor tools in this session?** The bundled `scripts/driver.py` provides the same
  editor calls (use `python3` on macOS and Linux). With tools, use the tools. Start with
  `python scripts/driver.py status`; add `launch` before it if no editor runs. See
  [transports](references/transports.md) for connection and usage details.
- **Exported game:** Use the game-code skill's playtest reference and a Development
  export with its game agent door enabled. The game has its own tools.

The tools' names carry the client's prefix, with `_` for the dot: `ngine.call` is
`mcp__plugin_apeiron_ngine__ngine_call` in the Claude Code plugin. An op without a tool of its
own runs through `ngine.call {op, args}`.

## Sign in

A shipped editor answers an agent only while it is signed in to an Apeiron account. Until then
ops answer `not_entitled`:

1. Call `account.sign_in {}`. It opens the approval page in the person's browser and returns
   `user_code` and `verification_uri_complete`. Give the person both. Only they can approve.
2. Repeat `account.status {}` every few seconds until `status` is `entitled`, then continue.
   A code expires; call `account.sign_in {}` again for a new one.

The person can also use the account chip ▸ Sign in in the editor. Never ask for their password.

## Orient, discover, edit and verify

1. Call `editor.context` first (`driver.py status`). Confirm the project, level and
   whether you are in Edit or Play. If busy or opening, wait and repeat the context
   call. Follow its recovery instructions after a failed open or a world warning.
   Read `project.memory.read` or `scene.describe` when the task needs them.
2. Use `ngine.search {query, kinds:["op"]}` and
   `ngine.describe {op}` for an unfamiliar edit. Open a matching section of
   `ngine.guide` or `ngine.recipes` for a workflow that spans several edits.
3. Send `ngine.call {op,args}`. Check the response for a refusal or approval
   requirement. Never try to route around a refusal through a second tool.
   Only a person can grant access, approve a destructive action or raise a budget.
   If a call times out, check state before attempting another write.
4. Verify the actual result. Read back the affected property for a numeric change.
   For a visible change, use `scene.screenshot` or `ui.screenshot` when the
   agent can see images. An applied response does not establish appearance.
   A queued call needs its completed result. For visual tasks, confirm the frame
   is settled before comparing. Summarize the result and any remaining blocker.

Some clients show you only the structured part of a tool reply and hide the text beside it, such as
where a picture was saved or a warning about the graphics card. So, by default:

- Give every `scene.screenshot` and `ui.screenshot` your own `path`, for example `path:"check-1.png"`,
  then open that file. A plain name lands in the project's `Saved/Captures` folder. If you cannot open
  files, pass `inline:true` instead.
- After visual work, when a picture looks wrong, and before you say you are done, call
  `logs.tail {lines:5, contains:"GPU fault"}`. No lines means no recent fault. The log covers the whole
  run, so read the time in front of each line. Tell the person about a new fault, and take the pictures
  made since then again.

Example from a connected editor:

```text
ngine.call {op:"editor.context", args:{}}
ngine.search {query:"look", kinds:["op"], domain:"env"}
ngine.describe {op:"env.apply_look"}
ngine.call {op:"env.apply_look", args:{name:"Golden Hour"}}
ngine.call {op:"env.lighting", args:{}}
ngine.call {op:"render.post_resolved", args:{}}
```

Start with the readback if the person only asked to inspect. Use a declared
look preset when asked for that preset. Changing the clock is a separate edit.

## Choose the right target

- In Play, confirm the target and permission before switching modes. Work in Edit
  for persisted level changes. Use `game.step {ticks:N}` while paused to make a
  playtest repeatable.
- A graph operation targets the relevant active asset editor. Check
  `ui.list_editors` and focus the intended asset with `asset.focus` before editing.
  Closing a tab can leave the asset with unsaved changes. Save only when requested.
- A capture reply that starts with `VIEW BLOCKED` is a picture of a wall: retake it at the viewpoint the line gives,
  or with `viewpoint:{best:"<entity>"}`, before you judge anything from it.
- Prefer screenshots from named or explicit viewpoints when the person is using
  the viewport. Tell the person which entity or panel to inspect. Use `ui.reveal`
  when they want the editor to show a change.
- A batch can include steps outside its undo group. Read the undo scope and check
  every step. Use `strict:true` when all edits must belong to the same undo action.
- Report an upstream failure or an approval requirement with the explanation
  supplied by the editor. When a timeout leaves the outcome unknown, re-read
  the state. For unfinished imports or cooks, observe their task status.

## References

| Reference | When to open it |
|---|---|
| [Connection and driver](references/transports.md) | Client setup, editor identity, port and driver commands |
| [Recipes](references/recipes.md) | Find a workflow for the task |
| [Conventions](references/conventions.md) | Argument keys, coordinates, asset IDs and clean captures |
| [Readback and captures](references/review-and-capture.md) | Verify a write, inspect a moving effect or report a limitation |
| [Refusals, Play and asset editors](references/editing-context.md) | Recover from blocked edits or check the active target |
| [Troubleshooting](references/troubleshooting.md) | Connection errors and sharing an editor |
