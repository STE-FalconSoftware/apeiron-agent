# A pawn's input: the input producer

Every pawn a player drives has **input glue**: the one function that turns the player's device into
the pawn's intent for the tick. The engine maps no device to movement by itself. The glue is either
a Blueprint `Event/ProduceInput` handler on the pawn or, in Rust, an `#[apeiron_sdk::input_producer]`
in a gameplay module. Both run on the same seam, once per tick in the Input phase, before movement,
on the path the net client and the replay build their packet on.

## The Rust producer

```rust
use apeiron_sdk::{Entity, Error, MoveFrame, ProducedInput, VerbCall};

/// The character's input this tick: the `Move` stick in the device's frame.
#[apeiron_sdk::input_producer(display = "My Pawn Input", category = "My Game")]
pub fn produce_input(_call: &VerbCall, controller: Entity) -> Result<ProducedInput, Error> {
    let mut input = ProducedInput::new();
    input.add_move(controller.action_vector("Move")?, MoveFrame::Device);
    Ok(input)
}
```

- `controller` is the controller whose device produces the input (`_controller` when the body does not
  read it: any verb argument may start with `_`, and its pin and key are the name without it). Inside the call,
  `controller.action_vector`, `is_action_pressed` and `action_value` read that device, exactly as
  `Input/*` nodes inside `Event/ProduceInput` do.
- `call.target` is the pawn.
- The pawn uses it when its **`InputProducer`** component (Details ▸ Gameplay ▸ Input Producer)
  names the row `plugin.<module>.<fn name>`. `game.verbs` lists the installed producers. When a pawn
  has both, the Rust producer produces.
- A pawn bound to a producer that is not loaded stands still, and Play names the module to build.
  There is no fallback glue.

## What a producer answers: `ProducedInput`

- **`add_move(v, frame)`** adds to the tick's move (the `Intent/AddMove` node). Several calls add up;
  the last frame wins; the engine clamps the sum to length 1.
- **`MoveFrame`**: `Device` (the device's own frame: the camera's yaw for a keyboard or stick),
  `Camera`, `Pawn` (x = right, y = forward relative to the pawn's facing) or `World` (x and z; y climbs
  when flying or swimming). A pawn following a move order adds
  `call.target.move_to_direction()?.direction` in `MoveFrame::World`.
- **`hold(action, held)`** drives a declared action held or released this tick, overriding the device
  (the `Intent/SetAction` node). Its press and release edges follow from the last tick.
- **`set_axis(action, value)`** drives a declared axis action (Axis1D, Axis2D, Axis3D) to a value this
  tick, held while it is driven (the `Intent/SetAxis` node). It is how a value only this player's
  machine knows reaches the server: the ground under its cursor, a twin-stick aim, the point of an
  order. Declare the action, bind nothing to it, set it here, and read it in a system with
  `pawn.action_vector(..)`. A system that calls `ground_under_cursor` itself reads the cursor of the
  machine it runs on, which is never a remote player's.

```rust
use apeiron_sdk::{Entity, Error, ProducedInput, VerbCall};

/// Sends the point under this player's cursor with its `Order` press.
#[apeiron_sdk::input_producer(display = "Order Input", category = "My Game")]
pub fn produce_orders(call: &VerbCall, controller: Entity) -> Result<ProducedInput, Error> {
    let mut input = ProducedInput::new();
    if controller.is_action_just_pressed("Order")? {
        if let Some(ground) = call.target.ground_under_cursor()? {
            input.set_axis("OrderPoint", ground.point);
        }
    }
    Ok(input)
}
```

## The pass rule: which actions the pawn reads

**Every action the player's active input contexts bind is already in the pawn's intent before the
producer runs.** A producer lists none: Jump, Crouch, Run and a game's own `Fire` reach the pawn
without glue. The producer only adds the move and overrides an action with `hold` when the game
changes it (hold `Run` off while crouched, say).

So adding a `Fire` action takes two steps, and no producer change:

1. Declare it and bind a key: `input.declare_action {name:"Fire"}` then `input.bind {key, action:"Fire"}`
   (or Project Settings ▸ Input). An action no active context binds never reaches the intent and
   reads `false`.
2. Read it in a gameplay system on the pawn: `pawn.is_action_pressed("Fire")?` (or
   `is_action_just_pressed` for the edge). A pawn reads its intent, the same on every peer: the
   server, the owning client's predictor and a replay all see the same press.

Read actions on the PAWN, not on another entity: any other entity reads the local player's input,
which the server does not have for a remote player.

## Look is the controller's

The look (mouse, right stick) is not in `ProducedInput`. The player controller turns the camera; a
`MoveFrame::Device` or `Camera` move follows it. A game with its own player framework (no stock
controller) declares an `#[apeiron_sdk::connection_input]` instead, which answers a
`ConnectionInput`: the `ProducedInput` plus the look and the up/down axis.

## Pure by construction

A producer is a READ verb: it reads the device and the world and answers. It may call read verbs
only, and keeps no memory between calls, so every peer produces the same intent from the same input.
State the glue needs (a sprint TOGGLE) is game state: keep it in a `#[apeiron_sdk::component]` that a
system flips, and read it in the producer.

## Coming from another engine's character code

| Elsewhere | Apeiron |
|---|---|
| `SetupPlayerInputComponent` binding `IA_Move` / `IA_Jump` to member functions (Enhanced Input) | an `#[apeiron_sdk::input_producer]` that answers the move; Jump and every other bound action reach the pawn's intent without a binding |
| `AddMovementInput(direction, scale)` in the move callback | `add_move(v, frame)` on the producer's input |
| `UInputMappingContext` + `UInputAction` assets | input contexts and declared actions (`input.declare_action`, `input.bind`, Project Settings ▸ Input) |
| the action's triggered callback (`ETriggerEvent::Started`) | `pawn.is_action_just_pressed("Fire")?` in a gameplay system |
| a movement component's produce-input callback | the same seam: a pure function the engine runs for prediction and replay |

The binding is DATA on the pawn (the `InputProducer` row), not the class hierarchy, so a Blueprint
pawn becomes a Rust pawn by changing one field.

The templates' Rust flavour (`ngine new --template third_person --logic rust`) ships a working
producer in `Modules/<template>/src/lib.rs`.
