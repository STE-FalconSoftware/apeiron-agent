# Custom rendering from a module (your own compute, screen-space and post passes)

A module's rendering is DATA, not code: `gpu = "gpu.json"` in `module.toml` names a declaration of
buffers, textures, WGSL shaders and passes at named hooks of the engine's frame. The engine
validates each pass (the WGSL with naga, every `@group(0) @binding(n)` against what the pass
declares), schedules it, places the barriers and reports a verdict per pass by name (`gpu.status`,
Plugin Manager ▸ GPU Extensions). The module's Rust only drives it from gameplay. The same file
works on native and on the web. The full reference is the engine's `gpu` guide
(`ngine.guide {domain: "gpu"}`).

**Worked sample: `samples/custom-rendering`** (`ngine sample add custom-rendering <project>`). Its
README maps each effect to its hook:

| You want | Declare | Hook |
|---|---|---|
| a GPU simulation drawn as meshes, no readback | a compute pass writing instance records + a `GpuInstanceSource` on an entity with a `MeshRenderer` | `frame_start` |
| a screen-space pass over the G-buffer | bind `{engine: "scene_depth"}`, `gbuffer_normal`, `gbuffer_base_color`, `gbuffer_material`, `velocity` | `pre_lighting` (or later) |
| your own material domain | `material_domains: [{key, name, contracts: [{name: "mat_<key>_*", wgsl}]}]`, a graph whose Output domain is it, a `material` pass into a texture | any |
| an HDR post effect | `scene_color` read + `scene_color` write (`requires: ["scene_color_storage"]`) | `post_upscale` (stable, display-size image, metered and bloomed after); `pre_post_process` for work TAA should resolve |
| a display-referred post effect | the same | `post_post_process` |
| your own upscaler | read `scene_color`, `scene_depth`, `velocity`; write `upscale_output`; history in `display: 1` textures, gated on `Frame.history_valid` | `upscale` |
| a mask of some objects | a draw pass with `scene: {layers: <bit>}` into your texture | `pre_lighting` |

Rules that bite:

- Ship every GPU file at the module folder's TOP level (`gpu.json` and each `.wgsl` named by
  `path`): only those go into an exported game, and a nested path is refused in the editor too.
- An unknown key is refused by name. `enabled: false` ships a pass off, and
  `gpu_set_pass_enabled(pass, on)` turns it on from gameplay (Blueprint and Rhai call the same verb).
- Sizes: `screen: 1` is the internal render allocation, texel for texel with the engine targets.
  Clamp loads to `Frame.view_rect.xy` (Dynamic resolution moves it). `display: 1` is the output size.
- `Frame` (bind `frame_uniform: true`; declare a prefix) carries the time, `pre_exposure`
  (HDR `scene_color` is radiance times it), the upscale lanes, `view_rect` and the main camera:
  `view_proj`, `inv_view_proj` and `prev_view_proj`, all camera-relative. The `velocity` target holds
  object motion only; reproject a static pixel through the camera matrices.
- No sampler is bound: filter with `textureLoad` taps.
- A pass that needs a device feature lists it in `requires`. A device without it skips the pass and
  names the feature in its status; the engine's own work runs in its place.
- Drive passes from gameplay with `gpu_set_param(name, value)` on a declared `params` row (a
  presentation write: never replicated, a no-op on a dedicated server). Never feed a GPU readout back
  into game rules: it is late and device-dependent.

There is no raw command-encoder access from a module, the agent door or the web: everything above is
declared data, so the engine can refuse a wrong pass instead of losing the frame.
