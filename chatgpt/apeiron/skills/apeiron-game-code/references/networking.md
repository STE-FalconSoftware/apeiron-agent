# Networking from a gameplay module

The vocabulary a game declares; the engine's network backend does the work. Every call below is an
`apeiron_sdk` verb (most in the experimental tier) and the same row is a Blueprint node and a Rhai
function, so a module and a designer's graph drive one network layer.

## Game code declares networking; the engine's backend does it

- **State** replicates by DECLARATION: a `#[apeiron_sdk::component(replicate = ...)]` travels to the
  clients (`true` / `broadcast` to everyone who can see the entity, `owner` to its owning player,
  `skip_owner` to everyone else, `initial_only` once at spawn; `false` stays on the server). A
  declared resource takes `replicate = true | broadcast | false`. A replicated component travels per
  member: change one field of a 20-field component and one field goes out. The declaration is the
  whole opt-in: on a server, an entity holding a replicated module component replicates with no
  `Replicates` tick (a placed one binds each client's own copy of the level entity), and a resource's
  holder goes to every client wherever they are. The clients must have loaded the same modules.
  A part of a spawned prefab with such a component (the gun in a character's hand) is matched with the
  client's own copy of that part. The stat block (health, any declared stat)
  replicates without a declaration: every client in view is sent every stat's base value. A stat declared
  `owner_only` (`stats.declare`, or Tools > Gameplay Data; health too) goes to the owning player's client
  alone. With the abilities module, running effects replicate the same way: everyone in view gets their
  identity, tags, stacks and end tick, the owner their modifiers too, so its stats fold as on the server.
- **Looks are each screen's own**: `set_visible`, tints and material colours change only the machine that calls
  them. Decide them in a `site = everywhere` system from replicated state (which gun is held), not in the
  authority's system that changed it.
- **Messages** are addressed to an ENTITY, never a connection, and are always asynchronous (a reply
  is another message): `me.send_to_server_with("chat/say", SendToServerOptions { args_json: r#"{"text":"hi"}"#, ..Default::default() })?`,
  `send_to_owner`, `multicast` (`reliable: false` in the options sends once on the unreliable channel). The
  receiver hears the `net_event` event: subscribe `events = [net_event]` and switch on `ev.name`,
  reading the arguments with `ev.text_arg` / `ev.number_arg` / `ev.entity_arg`.
- **Channels** (`listen` / `broadcast`) are local to their world until made replicated:
  `me.replicate_channel("Match.Score", "all", "")?` on every peer. Audiences: `owner`,
  `owner:<field>`, `group:<int field>` (players put in a group with `set_audience_group`),
  `netgroup:<int field>` (`net_group_create` + `set_net_group`), `relevant` (the clients that can see
  the source), `radius:<metres>` and `authority` (a client's broadcast goes to the server).
- **Who is who**: `me.has_authority()?`, `me.is_server()?`. On a client, a
  system reads replicated or local state only and gates any change on authority.
- **Whose pawn is this**: `pawn.is_locally_controlled()?` is true when a player at THIS machine drives
  it (the listen-server host's own pawn, a client's own, every split-screen seat; nothing on a
  dedicated server; never an AI's pawn). `Entity::WORLD.local_player_pawn(i)?` is local player `i`'s
  pawn (0 = the primary player; `Entity::WORLD` when there is none) and
  `Entity::WORLD.local_player_count()?` how many there are. Gate presentation on them: a camera zoom, a
  first-person body, the HUD's numbers (publish the primary player's, not "the lowest-id pawn's").
- **Hitscan in a networked game**: `shooter.raycast_rewound(origin, dir, max)?` is `raycast` judged
  where the shooter SAW the targets: on the authority with lag compensation on, players and other
  recorded hittables are rewound to the shooter's view tick (clamped to the window and its round
  trip) while walls stay present and still block. On a client, single-player or with lag compensation
  off it is exactly `raycast`, so one call is right everywhere. Call it from an authority system with
  the shooter pawn as `self`.
- **A client hears changes**: the `rep` event (a replicated component on this proxy changed;
  `ev.text_arg("component")` names it) and `net_array_item`.

**Validating a client's RPC before it runs**: the server asks the
engine hook `net.validate_rpc(event, args_json, sender) -> bool` on the RPC's target. A module fills
it with one of its read verbs, `#[apeiron_sdk::verb(read)] fn validate_rpc(call: &VerbCall, event:
String, args_json: String, sender: Entity) -> Result<bool, Error>` (answer `true` for events it does
not judge), plus a `[[hook]]` line in `module.toml`: `name = "net.validate_rpc"`, `verb =
"validate_rpc"`. A `false` drops the RPC and counts a strike against the sender (kicked after
`NGINE_RPC_STRIKES`, default 3). A Blueprint `Event/OnValidateNetEvent` handler and a Rhai
`validate_<name>(args)` function judge the same RPCs.

**A list that replicates per item**: put `#[net_array]` on a component's
`Vec<Item>`, where `Item` is a `#[apeiron_sdk::record]` with an integer `id` field (its stable id; keep
a `next_id` counter beside the list so a removed id is never reused). Adding, changing or removing one
item sends that item, whatever the list's length; a client system with `events = [net_array_item]`
hears each one (`ev.text_arg("kind")` add / change / remove, `ev.number_arg("id")`,
`ev.text_arg("array")` the field). Items arrive on a client in id order. **A float's wire
precision**: `#[field(quantize = "cm")]` (`exact`, `cm`, `mm`, `net_quantize100`, `normal`,
`decimals:N`) on an `f32`, `f64`, `Vec3`, `DVec3`, `Quat` or `LinearColor`: the field then travels as its
own number at that step (a vector one number per axis, so only the axis that moved is sent). The same key on a
`#[apeiron_sdk::record]`'s field sets it for a float inside a list item or a map value. `game_module.new_component`
writes both: `fields:["slots: list<Slot> | net_array", "aim: Vec3 | quantize cm"]`.
Without it a field travels bit-exact inside its record. Example: `sdk/examples/inventory`. The
backend's feature check (`NetRequirements`) is for a game that replaces the network backend, which a
module never does.

## Replication bandwidth

Who receives an entity and how often are authored per entity: the
`NetRelevancy` and `NetUpdatePolicy` components (Details, or `scene.add_component`). An attached
entity with no `NetRelevancy` uses its parent's, and always arrives with its parents. A dormant entity costs nothing per tick until you flush it after changing it:
`me.flush_net_dormancy()?`, `me.set_net_dormancy("dormant_all")?`, `me.force_net_update()?` (Blueprint
`Net/FlushNetDormancy` / `Net/SetNetDormancy` / `Net/ForceNetUpdate`, Rhai `flush_net_dormancy()` /
`set_net_dormancy("dormant_all")` / `force_net_update()`). To see what each entity, component and
field costs on the wire, open Tools ▸ Network Profiler in Play, or ask the editor agent for
`net.profile {top:10}`.

## Players joining and the match

A module system hears `post_login` and `logout` (server only: `ev.entity_arg("controller")`, the
player's controller) and `set_match_state` (`ev.text_arg("state")`). It reads the match with
`Entity::WORLD.match_state()?`, moves it with `request_state("InProgress")` and ends it with
`end_match(winner_team)`. The match decisions are hooks asked of every rules entity (a Blueprint
`Event/InterfaceCall` on `Hooks`, or a script implementing `Hooks`; first answer wins):
`game_mode.choose_player_start(controller)`, `game_mode.ready_to_start_match`,
`game_mode.ready_to_end_match`, `game_mode.player_can_restart`. `game.call_hook {hook}` with no
target asks them all. A module answers a hook with one of its verbs: a `[[hook]]` row in
`module.toml`, `name = "<the hook>"` and `verb = "<the verb>"` (its arguments and return must match the
hook's), or `fills = "<the hook>"` on the verb. `game_mode.spawn_own_body` (asked of the joining
player's controller) builds the body a connection plays when Connection gets is `own_body`.
Much multiplayer logic needs no Rust at all: a Blueprint variable replicates when its `Variable/Set`
says `Replicated` or `RepNotify`.

## Sessions: letting players find each other

Create / Find / Join / Destroy Session: `me.host_session_with(HostSessionOptions { server_name: "My Server", max_players: 8, ..Default::default() })?` makes
the game a listen server and advertises it (on the LAN through the engine's built-in beacon by
default, or through the project's online backend), `find_sessions()` searches (`find_sessions_with` sets `max_results` and `lan`),
`join_session(address, id, attributes)` joins a row (the address is opaque: Steam's
`steam://<steamid>` joins over Valve's relay the same way), `destroy_session()` ends it and
`invite_friends()` opens the platform's invite overlay. Each returns a pending handle at once; the
outcome arrives as the `session_complete` event on the requesting entity (`ev.text_arg("op")`,
`success`, `error`, `results`). A joined session that ends against the player's will (refused at
login, kicked, banned, timed out, the link lost) answers the join's requester once more with `op`
`"network_failure"` and `error` `"<code>: <reason>"`. The same verbs are the Blueprint `Session/*`
nodes and Rhai `host_session` / `find_sessions` / `join_session` / `destroy_session`. A dedicated
server answers every session verb with a failure (it is advertised by its operator, not its
gameplay).

The engine ships no multiplayer front end: a game's own pages bind the `session.*`
view-model sources (`session.active`, `session.join_code`, `session.connecting`, `session.failure.*`,
`session.trust.*`) and call those verbs (`samples/menu-kit` is the example: `Session*` widgets and a
`SessionFlow` script). The exported game also hosts and joins from its command line:
`Game.exe --listen` (every interface on the project's server port; `--listen 17777` this machine
only, `--listen lan:17777`, env `NGINE_LISTEN`) and `Game.exe --connect <address>` (env
`NGINE_CONNECT`); `Game.exe --help` lists every flag. A host prints its CONNECT STRINGS ("join with:
quic://ip:port?certhash=<sha256>") in its log and in its `host_session` outcome (its session row's `connect` attribute);
joining with one pins that exact certificate, so a self-signed listen server needs no trust prompt and
no person. A `join_session` by a search row's `id` pins what the search advertised.
`Project/Game` `background_fps` (default 30, 0 = off) caps only the RENDER of an unfocused player
window; the sim and net keep their rate.

## Replays

`me.start_recording_with(StartRecordingOptions { name: "final" })?`, `stop_recording()`, `play_replay("final")` (Blueprint
`Replay/StartRecording` / `StopRecording` / `PlayReplay`, Rhai `start_recording(name)` /
`stop_recording()` / `play_replay(name)`). A server (dedicated or listen) records its replication
stream plus checkpoints to a `.ngreplay` (`NGINE_REPLAY_DIR`, default `Saved/Replays`;
`NGINE_RECORD_REPLAY` / `-record` records a dedicated server from boot); the editor or a player plays
it back as a spectator client (pause, 0.25x to 4x, scrub, follow a player). A dedicated server refuses
Play. Owner-only replicated fields are not recorded (the recording is a spectator's view).

## Steam, achievements and leaderboards

The online backend is the project setting `Project/OnlineServices` `bundle` (`local`, `lan`, `steam`
or `none`) plus `steam_app_id` (480, Valve's test app, until the game has its own). On `steam` every
service above runs on Steamworks (lobbies, rich presence, overlay invites, Steam Cloud) with no code
change; if Steam cannot start, the project runs on LAN and `services.state` says why.

Achievements and stats: `me.unlock_achievement("FIRST_WIN")?`,
`achievement_progress(achievement, current, max)`, `set_player_stat(stat, value)`, answered as the
online module's `OnAchievementComplete`, a `custom` event of that name (the latent `engine.unlock_achievement` / `achievement_progress` / `set_player_stat` nodes,
Rhai `unlock_achievement` / `achievement_progress` / `set_player_stat`). Write achievements on the
player's own process: a server answers every write with a failure. Leaderboards:
`me.submit_score("Arcade", 1200)?` and `read_leaderboard(board)` (`read_leaderboard_with` sets `range`, `start`, `count`; the
latent `engine.submit_score` / `engine.read_leaderboard` nodes, Rhai `submit_score` / `read_leaderboard`).
Shipping: `steam_api64.dll` beside the exe, `steam_appid.txt` in development builds only; test with
two Steam accounts on two machines.

## State no player owns

A guild's roster, a survival base or the season's state is a shared record on the server's durable record
store, read and written by server code: `read_shared_record(key)`, `write_shared_record(key, fields, expected)`,
`delete_shared_record(key, expected)` (latent, on every tier). `fields` is a map of text. `expected` is the revision
the read answered (`0` = the record must be new); when another server changed the record first, `failure` says
`conflict`: read it again, apply the change again, write again. To move something between a player and a record,
give the write `commit = "tag"` and call `commit_records(players, "tag")` later in the same tick: both land or
neither does. Store players by `player_identity(player)`, not by entity or display name. A server whose store
does not survive a restart refuses these.

Entries that pile up (letters for an offline player, a guild's history, turn notifications) are a shared list under
the same kind of key:

- `append_to_shared_list(list, fields, max_entries, max_age_secs, drop_oldest)` answers the entry's `number`, which only
  grows. A list at `max_entries` drops its oldest entry; with `drop_oldest = false` it refuses, which is what a
  letter that carries an item needs.
- `read_shared_list(list, before, after, limit)` answers `entries` (`number`, `time`, `fields`), oldest first, and
  `more`: the newest page, the page before a number, or what arrived after one. Keep the last number you showed to ask
  for the rest.
- `delete_shared_list_entry(list, number)` fails when the entry is already gone.

Both changes take `commit` too. Send an item by letter: write the sender's record and append the letter in one commit.
Claim it: delete the entry and write the receiver's record in one commit, so two claims never both give the item.
Your server code decides who may read a list and who the sender is; take neither from a client. An append on
another server shows on the next read: nothing is pushed.

## Voice chat

Built in, no code: the project setting `Project/Voice` (`enabled`, `mode` push_to_talk / open_mic,
`ptt_key`, `vad_threshold_db`, `channel` all / team / proximity, `proximity_range_m`) turns it on for
every network session; the server relays Opus packets on the unreliable channel and never feeds them
to the sim. Code mutes and reads talkers with `me.voice_mute(talker, true)?`,
`voice_set_volume(talker, volume)`, `voice_is_talking(talker)` (`-1` = the local player) and
`voice_local_talking()`, and hears `OnTalkingChanged` as a `custom` event of that name (Blueprint `Voice/*` nodes and
`Event/OnTalkingChanged`, Rhai `voice_mute` / `voice_set_volume` / `voice_is_talking` /
`voice_local_talking` and `fn on_custom(name, ev)` with name `OnTalkingChanged`). Voice is presentation: never branch the
simulation on it.
