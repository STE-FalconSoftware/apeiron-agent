# Apeiron for ChatGPT and Codex

The plugin `apeiron` lets your agent work with you in the Apeiron Engine editor: skills for the editor and
for game code, and a local MCP server that opens your project in the editor.

## Where it works

The server runs on your own computer, next to the editor, so your agent has to run there too.

**This plugin is new.** On Windows we tried this: it installs, connects, and calls the editor's tools, with the Codex
program that comes with the ChatGPT desktop app. We have not yet tried it in a real chat, from the app's **Plugins**
tab, or on Linux. If something goes wrong, please [tell us](https://github.com/STE-FalconSoftware/apeiron-agent/issues).

| Where you use it | State | How |
|---|---|---|
| ChatGPT desktop app, in a chat that works in a folder on this computer | Connects and calls tools: tried. A real chat: not yet tried | Install the plugin |
| Codex CLI | Connects and calls tools: tried. A real session: not yet tried | Install the plugin |
| Codex IDE extension | Not yet tried. It does not load plugins | `ngine mcp install --client codex --scope user --skills` |
| ChatGPT on the web, on a phone, or a chat that runs in the cloud | Cannot work: they cannot reach your computer | |

## Install

1. Install the engine from [www.apeironengine.com/download](https://www.apeironengine.com/download). It puts
   the `ngine` command on your PATH. Quit and reopen the ChatGPT app or your terminal afterwards.
2. In a terminal with Codex CLI:

   ```
   codex plugin marketplace add STE-FalconSoftware/apeiron-agent
   codex plugin add apeiron@apeiron
   ```

   For the desktop app, restart it afterwards: the marketplace is then in its **Plugins** tab.
3. Open your project's folder and start a new chat or session. Ask: *Connect to the Apeiron editor and tell me
   what is open.*

The first `ngine` call opens the editor on that folder's project; the editor it opened closes when the
session ends. There are no ports or tokens to set up.

**Sign in once.** The editor answers an agent only while it is signed in to your Apeiron account. Your agent
starts the sign-in and gives you a link and a code to approve, or use the account chip ▸ **Sign in** in the
editor.

**Update** after each engine update, then start a new chat:

```
codex plugin marketplace upgrade apeiron
```

Use the plugin or `ngine mcp install`, not both.

## What is in it

| Piece | What it does |
|---|---|
| **MCP server `ngine`** | Picks the engine version your project is pinned to (else the newest), attaches to the editor open on this folder's project or starts one. |
| **Skills** `apeiron-editor`, `apeiron-game-code` | How to drive the editor, and how to write game code in Rust modules. |
| **Area skills** and **`recipes`** | One skill per focus area and one index. They point the agent at the workflows the running editor serves. |
| **Task skills** | `status`, `launch`, `new-project`, `lookdev`, `connect-web`, `report-feedback`. |

Pick a skill with `@` in the app or `$` in the CLI, or just say what you want. The agent asks before it runs an
`ngine` tool, as your approval settings say.

The agent's edits have their own undo history: ask it to undo its last change. **Window ▸ Agents** in the editor
shows what each agent is doing.

## When something does not work

Ask for the `status` skill first, or run `ngine doctor` in a terminal.

- **No `ngine` tools.** The `ngine` command was not on PATH when the app started. Install the engine, quit and
  reopen the app, and start a new chat.
- **`not_entitled`.** The editor is not signed in; see [Install](#install).
- **SKILL MISMATCH.** The plugin and the engine are too far apart. The message says which one to update.

Questions and ideas: [issues](https://github.com/STE-FalconSoftware/apeiron-agent/issues) (public).
Private: support@apeironengine.com.
