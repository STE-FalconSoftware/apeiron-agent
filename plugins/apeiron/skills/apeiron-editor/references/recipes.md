# Which recipe for which task

Call `editor.context` first. For a task that needs a workflow, use the table below to find
a recipe, then fetch it with `ngine.recipes {name:"<id>"}` or the driver's `recipe <id>`.
The live editor serves recipes for its build. Read the relevant part for your task.

In the Claude Code plugin each focus area is an `area-<name>` skill that names its recipes, and the
`recipes` skill lists every recipe. Both only point: load the recipe itself by id.

## Recreating a reference image (read these TOGETHER)

A reference image is several problems at once, and each recipe owns one. Read all of them before the
first edit, then follow `authoring/scene-recreation` as the spine:

| Recipe | What it owns |
|---|---|
| `authoring/scene-recreation` | Recreate a reference image as a 3D scene: camera-match, layers, system routing, per-element score. |
| `authoring/vfx-from-reference` | Recreate a reference effect (fire, smoke, sparks, glow) with vfx.template + vfx.bake, judged over time. |
| `authoring/lookdev` | Judge and drive a shot (values, silhouette, palette, depth) via environment, grade and fog. |
| `authoring/texture-graph` | Author a procedural material from a reference image: one-call spec, contact sheets, wiring rules, a numeric stop. |
| `authoring/material-graph` | Build a surface in the material graph - slot vs template vs graph, one-call chains, pin types, G-buffer lanes. |

## Session discipline (read these first)

| Recipe | Read it when |
|---|---|
| `ngine/00-orientation` | first session driving the Ngine editor over MCP; connected to ngine and unsure where to start |
| `ngine/01-run-headless` | running the editor headless in a container; launching ngine without a display or gpu |
| `ngine/02-discovery-budget` | looking for an editor op, graph node, or SDK function; deciding whether to call guide, search, or describe |
| `ngine/03-verify-everything` | verifying a mutation actually landed; an op returned ok but the change is not visible |
| `ngine/04-conventions` | unsure what an op argument is called; an arg key was rejected as unknown |

## Focus areas

| Area | What it covers |
|---|---|
| `areas/characters` | Focus area — importing, rigging, skinning, posing and animating characters, attaching props, and verifying a bind with numbers. |
| `areas/environment` | Focus area — terrain, erosion, cliffs, foliage, water, sky and atmosphere — which systems build an outdoor world and which recipes to read first. |
| `areas/gameplay` | Focus area — rules, pickups, HUD, Blueprints, Rhai scripts, Rust code tiers, AI and multiplayer — and proving the logic RAN with stepped play. |
| `areas/lighting-lookdev` | Focus area — sun, sky, local lights, GI, exposure, grade and post — and the numeric loop that judges a shot instead of eyeballing it. |
| `areas/materials` | Focus area — material graphs, procedural texture graphs, vector (SVG) art, tiling, cut-outs and surface breakup — and how to judge a surface. |
| `areas/procedural-modeling` | Focus area — Loom, the procedural node graph — kitbashed architecture, arrays, curves, sweeps and reusable assets with published parameters. |
| `areas/reference-recreation` | Focus area — rebuild a photo, concept frame or screenshot as a 3D scene — the recipe loop, the camera solve and the companion recipes. |
| `areas/vfx` | Focus area — fire, smoke, sparks, glow, steam and volumes — the effect systems, and judging an effect over TIME rather than from one frame. |

## Authoring

| Recipe | Read it when |
|---|---|
| `authoring/character-from-prompt` | make me a character / creature and animate it; a generated (Meshy) or imported (glTF / FBX) model should end up walking in the level |
| `authoring/character-rig` | importing a character, FPS arms, or any rigged mesh; putting a weapon, tool or prop in a character's hand |
| `authoring/cinematic-sequence` | asked for a video, a movie, a clip, an mp4, or to turn an animation into a video file; moving the camera along a path, or cutting between cameras |
| `authoring/contact-points` | the support hand on a rifle's handguard, both hands on a box, a steering wheel; hands and feet on a ladder, a hand on a door handle or lever, sitting on a chair |
| `authoring/lighting` | light a scene, or relight one that reads flat; a light you placed appears to do nothing |
| `authoring/lookdev` | the render is technically correct but looks flat, muddy or amateur; asked to make a scene look good, cinematic or hero-worthy |
| `authoring/loom-kitbash-architecture` | building architecture in the editor with no shipped generator for it; need an arch, tower, column, plinth, stair or battlement |
| `authoring/loom-subassets` | a world.script node has grown past the point where a human could tune it; the same part appears more than once in a model (a window, a wheel, a hull panel) |
| `authoring/material-graph` | author a PBR material as a node graph on an entity; the material renders flat near-white, or black, and nothing you wire changes it |
| `authoring/model-this` | model this: block out a doorway, an archway, a step, a crate or a pillar; make a mesh in the level and shape it; cut a hole in this wall |
| `authoring/pose-by-text` | posing a character or creature for a still, a key, or a shot; a hand must hold a prop, touch something, or reach a point |
| `authoring/post-process` | tuning bloom, exposure, tone mapping, vignette, sharpen or the colour grade; an effect toggle or a preset 'did not apply' |
| `authoring/procedural-cliffs` | making cliffs, rock faces or escarpments from a terrain; converting a terrain mask into geometry instead of a splat texture |
| `authoring/rig-verify-fix` | a bind is done and you need to know whether it is any good; the skin tears, stretches, collapses or passes through itself |
| `authoring/scene-recreation` | recreate a reference image or concept frame as a 3D scene; handed a photo or screenshot and asked to build it in the editor |
| `authoring/spatial-placement` | place props on a shelf, a table, a floor or a terrain and have them sit on it; what is at this pixel, what is under this prop, how high is this surface |
| `authoring/take-polish` | a blocked or splined take moves but looks floaty, skates or runs like a chicken; feet slide, sink into the floor or a box, or hover above it |
| `authoring/terrain-erosion` | making terrain look eroded or weathered; adding rivers, valleys, gullies or talus to a landscape |
| `authoring/terrain-island` | build an island, atoll or archipelago landform; a shoreline at a chosen sea level with a sea floor beyond it |
| `authoring/terrain-peak` | build a mountain, alpine summit or massif; the reference is a tall peak with ridges, not a hill |
| `authoring/terrain-quick-color` | colour my terrain; quick color a heightfield |
| `authoring/terrain-river-valley` | build a river valley, a forested valley with a river, or a canyon floor with water; recreate a reference heightfield network that carves a river and erodes the result |
| `authoring/terrain-slab-lookdev` | recreate a terrain reference image in the Loom graph; make a heightfield a solid block with visible cut sides |
| `authoring/terrain-worldgraph` | authoring terrain through the world graph; surface layers or masks not showing on terrain |
| `authoring/texture-graph` | author a procedural texture or material from a reference photograph; build a tiling surface — stone, brick, cobble, plaster, wood, metal — in the texture graph |
| `authoring/vault-mantle` | making a character climb over a low wall or an obstacle; a vault, a mantle, a climb onto a ledge, a lunge that must end at the enemy |
| `authoring/vegetation` | build a tree, conifer, shrub, bush, fern, grass clump, vine or ivy; turn a leaf texture or a foliage atlas into leaf cards |
| `authoring/vfx-from-reference` | recreate this fire / flame / flamethrower / smoke / explosion from a reference; make the effect look like the reference image |

## Gameplay

| Recipe | Read it when |
|---|---|
| `gameplay/abilities-and-state-trees` | an ability needs logic beyond applying its effects (a combo, a montage hit window, a charge); waiting for an input press, a montage notify or a gameplay event inside an ability |
| `gameplay/abilities-in-rust` | write abilities in rust; gameplay ability system from a wasm module |
| `gameplay/ai-in-rust` | a behaviour-tree condition or action the shipped palette does not have (threat, leash, faction, a game rule); an EQS test, an EQS generator or a perception sense of your own, written in a module |
| `gameplay/arena` | make an arena shooter; player vs waves of enemies |
| `gameplay/blueprints` | building or editing a blueprint graph over mcp; the blueprint is attached and the entity does nothing |
| `gameplay/code-tiers` | should this be a script or code; which code tier - write it in rust |
| `gameplay/dash` | add a dash; dodge roll / quick step / blink forward |
| `gameplay/ea-game` | build the early access game; a complete game from the third person template |
| `gameplay/enemy-that-attacks` | an enemy that attacks me; the AI chases but never hurts the player |
| `gameplay/experiences` | several game modes in one project; Lyra experiences / game features |
| `gameplay/first-game` | make a simple game; a game where you collect things to win |
| `gameplay/first-person-shooter` | make an fps game; first-person shooter, a shooter game, a gun I can shoot |
| `gameplay/game-hud` | score / lives / timer display; show the player's health, ammo or score on the screen |
| `gameplay/game-shell` | main menu / title screen for the game; game over screen / you win screen |
| `gameplay/grid-puzzle-controller` | make a tetris game; make a snake game |
| `gameplay/multiplayer` | making a multiplayer game, players who join the same match over the internet; testing a game with several players |
| `gameplay/play-step-verify` | play testing a game deterministically over mcp; stepping the simulation an exact number of ticks |
| `gameplay/presentation-in-rust` | play a montage, chain a combo section or read a montage's state from a wasm module; set an anim-graph parameter, an IK goal, a layer weight, or read a socket from code |
| `gameplay/projectile-weapon` | shoot fireballs / rockets / arrows; a projectile weapon |
| `gameplay/rhai-scripting` | attaching a rhai script to an entity over mcp; the script compiles and nothing happens |
| `gameplay/runtime-world-from-rust` | play a cutscene from code; put the player character into a sequence |
| `gameplay/rust-components-and-systems` | write gameplay systems in rust; attach an entity to another from code |
| `gameplay/rust-module-state` | add a component in rust without the engine source; a rust system that keeps per-entity state (score, cooldown, ammo) |
| `gameplay/ship-kit` | build an installer (Setup.exe) players double-click; Linux build / tarball / AppImage |
| `gameplay/team-modes` | a team deathmatch; control points / capture zones |
