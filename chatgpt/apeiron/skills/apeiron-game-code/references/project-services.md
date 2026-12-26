# Networking, saves, settings and screens

## Networking, saves, settings, screens

**Networking is declared, not implemented.** Declared components replicate by their `replicate`
key; game events travel with `send_to_server` / `send_to_owner` / `multicast` and arrive as the
`net_event` event. Sessions, replays, achievements, leaderboards and voice:
[networking.md](networking.md).

**Player settings.** The engine ships no menu: it publishes every settings page's rows as data
(`settings.pages`, `settings.rows.<page>`), saved per player and applied live; a game's own settings
screen draws them. Code reads and writes them by key (`graphics.quality`, `graphics.<group>`,
`graphics.resolution_scale`, `graphics.aa_method`, `interface.ui_scale`, `interface.text_scale`,
`audio.<bus>`, `controls.sensitivity`, `controls.invert_y`, `controls.key.<Action>`,
`controls.pad.<Action>`, `access.*`): `me.user_setting("controls.invert_y")?` /
`me.set_user_setting("audio.music", "0.5")?` (the Blueprint `Settings/GetUserSetting` /
`SetUserSetting` nodes, Rhai `user_setting` / `set_user_setting`); `game.user_settings` lists every key.
Any scalability setting is reachable too, by `cvar.<setting>` (the keys `render.scalability` lists):
`me.set_user_setting("cvar.display.max_surface_scale", "1.5")?` is the player's override of the display
density, `"auto"` clears it so the device's value rules again; `me.user_setting("cvar.<setting>")?` reads
the override (empty: none). Build a settings row for any knob this way (display density, a shadow slider,
a 30/60 frame budget).
A write applies next frame. Never branch the simulation on a setting. A game whose OWN code moves
the camera or the screen (head bob, FOV kicks) reads `access.reduce_motion` and stills it.

**Showing an event on the HUD.** Only `gameplay` systems hear `events`: let one write a component
or resource, and let the `late` system that drives the HUD read it.

**Warm-up.** `me.configure_match` with start on Play off, then `request_state("Custom:1")`, then
`request_state("Playing")` when enough players are in (server only): it starts the match and its
clock. From a custom phase entered during a match it resumes that match. The same fits a racing
countdown or a co-op lobby.

**Screens (menus over the HUD).** Save a widget to the project's library (UI Designer ▸ Library or
`gui.library {action:'save', name}`), then open it in play with `me.ui_push_screen("Inventory")?` and
close it with `me.ui_pop_screen("")?` (Blueprint `UI/PushScreen` / `UI/PopScreen`, Rhai
`ui_push_screen` / `ui_pop_screen`, or a button action `screen.back`). A screen can be modal, closes
on Escape / pad East, and pauses the game's keys and mouse while it shows (`input: menu`).

**Captions and subtitles.** The Blueprint `UI/ShowCaption` node and Rhai
`show_caption(text, speaker, kind, seconds)` put a line on the player's caption track; a module calls
`me.show_caption_with("Go.", ShowCaptionOptions { speaker: "Ada", ..Default::default() })?` (`kind` is `speech` or `sound`, `seconds` 0 = reading
time). It is presentation: a dedicated server has no caption track, so call it from a system that
runs where the player is (`site = "client"` or `"everywhere"`).
A sound's own caption needs no call: an entry `caption.sound.<clip>` (`Door creaks`, no brackets) or
`caption.speech.<clip>` (`Ada | Go.`, the speaker optional) in the project's language tables shows
whenever the player hears that clip, in the current language (Tools ▸ Localization or
`gui.loc_tables {action:"set_entry"}`). `<clip>` is the imported clip's name, not a sound cue's.
Players turn captions on in Options ▸ Accessibility (`access.captions`); `game.captions` reads what
is on screen.

**Effect parameters.** A VFX effect declares typed user parameters (`vfx.param {action:'list'}`); a
module drives a placed instance with `effect.set_effect_float("flame_length", 2.0)?`,
`set_effect_color` and `set_effect_vector` (Blueprint `VFX/SetEffectParameter`, Rhai
`set_effect_param`). Presentation, not replicated: each peer sets its own, from replicated state.
