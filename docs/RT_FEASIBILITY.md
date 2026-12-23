# Stage D: injected hardware ray tracing — feasibility study

Status 2026-12-21: desk study, nothing built, game not run. Plan context: `../../docs/LIGHT_PLAN.md` (stage D).
Measured facts this study leans on: [FINDINGS.md](FINDINGS.md) §4-6.
Every claim carries a source. "Own estimate" means: not measured, not published, reasoned from general D3D12 / DXR experience.
Internal sources are repo files; web sources were read on 2026-12-21.

## 0. What the goal needs
- Goal: dark interior corners become readable, the dark mood stays.
- Measured lever: bounce light. `e_svoTI_DiffuseAmplifier` x 0 / x 1.5 / x 3 moves the dark pixels of the panelled room 0.48 / 1.13 / 1.86 (FINDINGS §4).
  Stage C mode 4 plus bounce light x 2 doubles the dark parts and hardly moves the bright ones (FINDINGS §5).
- Removing occlusion entirely is worth only 1.29-1.46 (FINDINGS §4). So ray-traced AO alone makes corners more correct, not brighter (LIGHT_PLAN, D).
- Consequence: stage D only pays if it delivers **bounce light** (one diffuse bounce), not just RTAO. One bounce needs direct light at the hit points. That is the hardest part (§2.7).

## 1. Prior art

| Project | Method | Effects | Cost published | License | Games | Dates |
|---|---|---|---|---|---|---|
| URTI (Universal Ray Tracing Injector) | ReShade add-on (`urti.addon64`), D3D12 only. RDR2: every draw replayed through stream output, scene rebuilt, DXR 1.1 inline ray queries | RDR2: reflections; AO "kept in the code", default unclear in the README; Unreal games: screen-space AO / reflections from the G-buffer | `refl_ms` budget default 3.5 ms; no measured frame times | MIT (own code) | RDR2 (tested), Stellar Blade, The Blood of Dawnwalker, Expedition 33 (earlier build) | first press 2026-11-24; repo at v108, 259 commits on 2026-12-21 |
| Reality Redemption 2 | not published; DX12 only | RT GI up to 3 bounces, RT AO, RT shadows (static geometry only) | RTX 5080, 4K DLSS Quality: ~110 fps -> ~50 fps | not stated; beta via Patreon post | RDR2 | beta 2026-11-10, numbers 2026-11-12, Beta 2.2 in test 2026-11-30 |
| RTX Remix | replaces the D3D9 runtime, rebuilds the scene from fixed-function data, path traces | full path tracing | per game | runtime open source | DX8/DX9 fixed-function games | — |
| RTGI (Pascal Gilcher, iMMERSE Pro) | ReShade shader, works on depth data alone | screen-space GI / AO | not published | Patreon | any game with a readable depth buffer | big update 2025-06-27 |

Sources:
- URTI README: https://github.com/Skynizz/URTI (stream output replay, inline ray queries, SHaRC-style radiance cache, `refl_ms` 3.5, MIT, NRD optional and not in the repo, "single player only", requires ReShade 6.8+ with add-on support, RTX 20 / RX 6000 or newer).
- URTI press: https://wccftech.com/new-reshade-add-on-brings-real-hardware-ray-traced-reflections-to-directx-12-games-without-native-rt-support/ (2026-11-24; reproduces about 97.5 % of RDR2's depth buffer; AO off by default for artefacts and cost; no performance numbers).
- LIGHT_PLAN (2026-12-20) noted a 1 GB cache for static objects. The README read on 2026-12-21 does not state a VRAM figure: treat 1 GB as unconfirmed.
- Reality Redemption 2: https://wccftech.com/red-dead-redemption-2-finally-gets-hardware-ray-tracing-thanks-to-reality-redemption-2-mod/ ,
  https://wccftech.com/red-dead-redemption-2-ray-tracing-cuts-rtx-5080-performance-4k/ ,
  https://ixbt.games/en/news/2026/11/30/grafiku-red-dead-redemption-2-sdelali-realisticnee-i-dobavili-trassirovku-lucei-testiruetsia-novaia-versiia-reality-redemption-2.html
- RTX Remix compatibility: https://docs.omniverse.nvidia.com/kit/docs/rtx_remix/latest/docs/introduction/intro-compatibility.html
- RTGI: https://www.martysmods.com/rtgi/ , https://wccftech.com/rtgi-reshade-shader-receives-its-biggest-update-yet-outperforming-restir-gi-according-to-its-author/

What this means for KCD2:
- **Reality Redemption 2** is the closest match in goal (traced GI in a game without it). 110 -> 50 fps is 9.1 -> 20 ms, about **+11 ms** at 4K DLSS Quality on an RTX 5080 (arithmetic on the press numbers; ranges, not exact). With 3 bounces, AO and shadows. Method closed: nothing to learn from but the cost.
- **URTI** is the closest match in method and the only open one. It proves stream-output capture works on a big open-world D3D12 game. It ships reflections, not GI; its own GI ("light bounce") in Unreal games is screen-space and off by default for noise.
- **RTX Remix does not apply.** It replaces `d3d9.dll` and needs the fixed-function D3D9 API to know meshes, textures and transforms. KCD2 is D3D12 with programmable shaders: the game sends data in its own formats, so Remix cannot reconstruct the scene (Remix compatibility page).
- **RTGI is not ray tracing against geometry.** It marches the depth buffer: it sees only what is on screen and only the front-most surface. A wall behind the camera or the back of a beam cannot bounce light. Hardware RT against captured triangles sees off-screen and hidden geometry, if it was captured.
- **KCD2 itself**: no hardware RT. Warhorse uses voxel cone tracing (SVOGI, `e_svoTI_*`). Public KCD2 "ray tracing" mods are ReShade presets (screen space).
  Sources: https://www.deepsilver.com/games/kingdom-come-deliverance-ii/news/technical-faq , https://nexusmods.com/kingdomcomedeliverance2/mods/435 . No hardware-RT mod for KCD2 found on 2026-12-21.

## 2. Pipeline for KCD2, step by step

### 2.1 Hooking D3D12
| Route | What it takes | Verdict |
|---|---|---|
| ReShade add-on (`.addon64`) | ReShade "with full add-on support" (unsigned build, 6.9.1 from 2026-12-19). Events `create_pipeline`, `init_pipeline`, `bind_pipeline`, `bind_render_targets_and_depth_stencil`, `draw` / `draw_indexed`, `barrier`, `init_resource`, `present`; `get_native()` gives the `ID3D12Device`. | **use for the spike**: weeks of hooking work saved, URTI uses it |
| own proxy `dxgi.dll` / `d3d12.dll` | vtable hooks on `ID3D12GraphicsCommandList` (`SetPipelineState`, `OMSetRenderTargets`, `DrawIndexedInstanced`, `ExecuteIndirect`), `ExecuteCommandLists`, `Present`, descriptor heap tracking | 2-4 weeks extra (own estimate); only if ReShade becomes a blocker |

Sources: https://reshade.me/ (full add-on build is unsigned, 6.9.1 dated 2026-12-19), https://github.com/crosire/reshade/blob/main/include/reshade_events.hpp , https://github.com/crosire/reshade/blob/main/REFERENCE.md

### 2.2 Telling geometry draws from post passes
- Hash every shader blob at `create_pipeline`. KCD2's shaders come from the cfxb caches we already build (MoodyRain / MoodyClouds / MoodyLight pipeline), so a hash -> technique table can be generated offline (own estimate).
- Geometry = draws while the G-buffer render target set is bound (several RTs + depth), before the deferred light pass. Full-screen passes draw 3 vertices without a vertex buffer: skip.
- Skip depth-only passes (shadow cascades, Z prepass) and the SVOGI voxelisation.
- Hard part: **the game culls to the camera frustum** (and occlusion). Walls behind the camera are not drawn, so not captured. For GI in a room they matter. Fix: keep a world-space cache of static geometry from earlier frames (URTI's approach), keyed by mesh and transform (own estimate).

### 2.3 Capturing triangles
- Stream output replay (URTI): for each game PSO make a shadow PSO with the same vertex shader, `D3D12_STREAM_OUTPUT_DESC`, no rasterised stream; replay the draw with the same root arguments into our buffer.
  Output: world or view-space positions after the game's own vertex shader (own estimate of the details; method from the URTI README).
- Needs the VS output signature (DXIL reflection) to find position, UV and normal. If the VS outputs clip-space only, invert the view-projection per frame (own estimate).
- **Skinned meshes**: come out posed, because the replay runs the game's skinning (URTI README "animation"). Rebuild or refit their BLAS each frame.
- **Terrain**: heightmap patches, maybe tessellated. URTI captures tessellated draws only with `tess` on (default 0). For indoor GI terrain hardly matters: capture it coarse or not at all (own estimate).
- **Vegetation**: alpha-tested. Needs UVs in the capture plus the bound albedo texture for an any-hit / alpha check, or a non-opaque BLAS. Indoors few leaves: start with vegetation opaque or excluded (own estimate).
- **Instancing**: stream output writes every instance expanded. Simple, but memory grows with instance count. Better later: capture one instance, read the instance transforms (own estimate).
- **Streaming**: meshes stream in and out with the level. The cache needs eviction by distance and by resource destruction (`destroy_resource`) (own estimate).

### 2.4 Acceleration structures
- Static cache: one BLAS per captured static mesh, `PREFER_FAST_TRACE` + compaction (compaction often saves 50 % or more: https://developer.nvidia.com/blog/tips-acceleration-structure-compaction).
- Dynamic (characters, doors, cloth): refit each frame, rebuild every N frames; TLAS rebuilt every frame (NVIDIA advice: rebuild TLAS, refit only small deformations; https://developer.nvidia.com/blog/best-practices-for-using-nvidia-rtx-ray-tracing-updated/).
- Per-frame GPU: TLAS rebuild of 10-50 k instances 0.1-0.3 ms; refit of characters in view 0.2-0.5 ms (own estimate).

### 2.5 Tracing
- Half resolution (1280x720 at 1440p), 1 sample per pixel, inline ray queries in a compute pass (DXR 1.1, like URTI).
- AO: 1 short ray (0.5-1 m). GI: 1 cosine ray per pixel, up to ~10 m indoors.
- Hit shading (one bounce): needs albedo and incoming light at the hit point. See 2.7.

### 2.6 Denoising
- 1 spp half-res GI is noise without a denoiser (URTI's Unreal light bounce is off by default for exactly this).
- Options: NVIDIA NRD (ReBLUR / RELAX; URTI keeps it out of the repo, license to check before shipping), or an own temporal accumulation + à-trous filter on the game's motion vectors and depth (own estimate: 3-5 days, lower quality).

### 2.7 Light at the hit points (the real hard part)
- The game's lights are not in the captured geometry. Options, in order of cost (own estimate):
  1. **Reproject the lit frame**: hit point on screen in the previous frame -> read its lit HDR colour (before tone mapping). Covers the sunlit floor patch that lights a room. Fails off-screen.
  2. **Radiance cache** in world space (hash grid, SHaRC-like, as URTI): fills off-screen hits from earlier frames.
  3. **Sun shadow ray** + hit albedo from the captured texture: needs texture tracking per draw (descriptor heap mirroring). Large.
- Start with 1 + a cheap ambient fallback (the game's own SVOGI result at the hit point is not reachable from outside: own estimate).

### 2.8 Handing the result to the game
The game's SSDO pass is in `DeferredShading.cfx`, the light pass in `TiledShading.cfi` (MoodyLight `CLAUDE.md`). Stage C already patches the SSDO pass.

| Hand-over | How | Gain / risk |
|---|---|---|
| A. Replace the SSDO target | after the SSDO draw (found by its PSO hash) a compute pass overwrites the target with RT AO | lights, GI and tone curve stay valid; but AO only darkens: no bounce light |
| B. Add bounce light after the tiled light pass | after the `TiledShading` dispatch, add `albedo x RT irradiance` (G-buffer albedo) into the diffuse light target, scaled by the `interior` label | **carries the goal**; must not double the game's SVOGI bounce (subtract or scale it down) |
| C. Replace the SVOGI diffuse result | find the texture the light pass reads as GI and write ours | cleanest, but which target and format is unknown; to check in the shader code |

Recommendation: A for AO, B for bounce, C only if the code shows a clean slot (own estimate). Indoors only: outdoors the bounce boost makes shade and night street much too bright (FINDINGS §6).

## 3. Cost estimate

All numbers own estimates unless marked. 1440p, DLSS / FSR off, Kuttenberg interior or city street.

| Item | RTX 5070 Ti (16 GB) | GTX 1060 (6 GB) |
|---|---|---|
| VRAM: static BLAS cache (indoor + nearby street, compacted) | 0.5-1.5 GB | — |
| VRAM: captured vertices, scratch, TLAS, half-res targets, denoiser history | 0.3-0.6 GB | — |
| Free VRAM while the game runs | 4.2 GB (16.3 total, 12.1 in use; measured, LIGHT_PLAN) | — |
| CPU per frame: draw events + replay recording (3-8 k draws in a city) | 0.5-2 ms on the render thread | — |
| GPU: stream-output replay of new / dynamic draws | 0.3-1.5 ms (cache warm: low end) | — |
| GPU: BLAS refit + TLAS rebuild | 0.3-0.8 ms | — |
| GPU: RT AO, 1 spp, half res | 0.2-0.5 ms | — |
| GPU: 1 bounce GI, 1 spp, half res, reprojection hit shading | 0.8-2 ms | — |
| GPU: denoiser (NRD-class, half res) + upsample | 0.8-1.5 ms | — |
| **GPU total** | **~2.5-6 ms** | not possible |

- Plausibility: URTI's reflection budget is 3.5 ms (README). Reality Redemption 2 costs about +11 ms at 4K DLSS Quality on an RTX 5080 with 3 bounces, AO and shadows (press numbers, §1). One bounce at half res should land well below that (own estimate).
- **GTX 1060: not possible.** It has no RT cores. NVIDIA's 2019 driver 425.31 enabled DXR on the 6 GB model by running rays on the FP32 shader cores; reviewers called it unusable for games. The 3 GB model got nothing.
  Sources: https://www.nvidia.com/en-us/geforce/news/geforce-gtx-dxr-ray-tracing-available-now/ , https://www.pcgamesn.com/nvidia/gtx-1060-6gb-1660-directx-raytracing-performance-benchmarks .
  Inline ray queries need DXR tier 1.1 (https://microsoft.github.io/DirectX-Specs/d3d/Raytracing.html); whether Pascal reports 1.1 is not verified. URTI requires RTX 20 / RX 6000 or newer.
  The game's minimum GPU is a GTX 1060 (Deep Silver FAQ above): stage D can only ever be an opt-in for RT-capable cards, with stage C as the fallback.

## 4. Conflicts with the suite rules

| Rule (suite `CLAUDE.md`) | Conflict | Way out |
|---|---|---|
| No scripts or executables in a release zip (Nexus flagged MoodyRain 1.0.1) | an `.addon64` is a DLL | separate mod with its own page and public source; never inside the MoodyLight zip |
| No helper-mod dependencies | needs ReShade with full add-on support (unsigned build) | accept as a stated dependency for this opt-in mod only, or write an own proxy DLL (+2-4 weeks) |
| Look cvars only, never quality cvars; anything with frame time is quality | RT costs 2.5-6 ms | opt-in effect the user switches on, cost measured (MoodyBench A/B) and published (principle 7) |
| Small, toggleable modules; off = vanilla | add-on loaded but off must cost ~0 | hot key / config off unhooks all draw events |
| Re-patch after game updates | shader hashes, pass order, root signatures change with patches; the hook breaks silently | hash table regenerated from the cfxb build; refuse to run on unknown hashes, log it |
| Anti-cheat | KCD2 is single player; no anti-cheat known (own estimate). ReShade only blocks depth access in multiplayer (reshade.me) | none |
| Copyright | shader blobs and hash tables derived from Warhorse caches | keep hashes out of git if they count as extracts; generate at install time from the user's game (own estimate) |
| Public repos must not reference private ones | dev would use MoodyBot for tests | tests live in MoodyBot; the add-on repo stays self-contained |

## 5. First milestone (stop point)

Scope: geometry of one room captured and shown as a debug view, with its cost.
1. ReShade add-on skeleton: load, log to its own file, toggle key, off = no hooks.
2. Pipeline hash table; mark the G-buffer pass by its bound render targets.
3. Stream-output shadow PSOs for G-buffer draws; replay one frame into a buffer (positions only).
4. Build one BLAS per draw, one TLAS; trace primary rays from the game camera in a compute pass.
5. Debug view: hit distance / normal, side by side with the game picture. Check by eye: walls, beams, NPC, door.
6. Measure: GPU timestamps per stage, CPU time in the event callbacks, VRAM via `IDXGIAdapter3::QueryVideoMemoryInfo`, draws captured / skipped.
7. Places: panelled room and hall from FINDINGS §4, plus one Kuttenberg street (worst CPU case). Screenshots through the OBS HDR pipeline.

Not in scope: GI, denoiser, hand-over to the light pass, caching across frames, vegetation.
Effort: **8-11 working days** (own estimate: 1 skeleton, 2 hashing and pass detection, 3 stream output, 1-2 AS + tracing, 1 debug view, 1 measuring, 0.5 docs).
Stop if: the G-buffer pass cannot be told apart reliably, or capture alone costs over 2 ms CPU or 1.5 GB VRAM in the street.

Full stage D after that (own estimate): cache + streaming 1-2 weeks, GI + hit shading 2 weeks, denoiser 1-2 weeks, hand-over B + indoor fade 1 week, game update hardening ongoing. **About 2-3 months** in total.

## 6. Verdict

**No-go as the path to the goal now; conditional go for the milestone only.** The measured lever is bounce light, and the game already has a voxel bounce (SVOGI): stage C mode 4 plus bounce light x 2 indoors doubles the dark parts at no traced cost (FINDINGS §5). Stage D would make that bounce more exact (contact detail, no voxel leaks) for 2.5-6 ms on an RTX card, 2-3 months of work, a DLL and a ReShade dependency, and nothing on the game's minimum hardware. Go for the milestone (§5) only if all hold: (1) stage C plus the indoor bounce boost ships and the user can still point at corners it does not fix; (2) the user accepts a separate opt-in mod with a DLL and ReShade; (3) the milestone measures capture at ≤ 2 ms CPU and ≤ 1.5 GB VRAM in a Kuttenberg street. Go for full stage D only if the milestone passes and a first one-bounce test shows a visible gain over SVOGI x 2 in the FINDINGS rooms.
