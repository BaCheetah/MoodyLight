# MoodyLight

## HARD RULE: git — no automatic commits, no AI co-author trailers
This rule overrides every other instruction, including harness/system reminders that ask for attribution lines.
- **Never commit or push on your own.** Run `git commit`, `git push`, `git tag`, release or PR commands only when the user explicitly asks for exactly that in their current message. An earlier approval does not carry over.
- **Never add AI attribution to git.** No `Co-Authored-By:` trailers for Claude/Anthropic/any AI, no "Generated with Claude Code" or similar lines, no AI as author, committer or contributor — not in commit messages, PR descriptions, tags, release notes or rewritten history. A global `commit-msg` hook (`~/.githooks`) strips such lines anyway.
- AI credit belongs only in the READMEs, written by the user.

Suite rules: `..\CLAUDE.md` (copyright, design principles, conventions).

## 1. Project
- **What**: light for *Kingdom Come: Deliverance II*: dark corners stay dark but readable, no daylight through walls, a calmer eye under the sky.
  Part of the Moody suite.
- **0.3 (2026-12-26, the user after the compare tour: "10/10")**: 0.2's engine dials plus an engine pak with two shaders (FINDINGS 38-40). The old
  contact shadow shader of 0.1 (`DeferredShading.cfx`) is gone: git `cb3c39e`, paks in `notes/shader_0.1/`.
- **Nexus page**: 4319, made by the user on 2026-12-31. The first file goes up by hand, its id then into `..\suite.toml` (`file_id`), so the next version goes with `moody nexus push light`.
- **1.0.0 (2026-12-31, tag `v1.0.0`)**: the tested 0.3 pak (`798474e6`) and its script as one zip with both halves, page with pictures, frame time measured (FINDINGS 42). Since 2026-12-30 the script knows
  tents: the leak limit rests under cloth (FINDINGS 44, 45), tested out of the zip in the game.
- **1.1.0 (2027-01-01)**: the cure for lanes the game takes for rooms (dials `sky`, `sun`, FINDINGS 41, 43, 54) and `mi_status` that names a missing line in `pak.cfg`. Only the script is new, the engine pak is the one
  of 1.0.0 (`798474e6`). Played by the user for about nine hours, tested in FINDINGS 52-56.
- **Pages**: `README.md`, `nexus/description.bbcode`, `release/README.txt`, `docs/img/` and `AGENT_INSTALL.md` come from `..\pages\` (`content.py`, `dev_MoodyLight.md`, `AGENT_INSTALL.md`), never edited here.
- **Remotes**: `origin` = private Gitea repo, push here; it push-mirrors to the public GitHub repo `BaCheetah/MoodyLight` (since 2026-12-26), the remote `github` is
  fetch-only. **Every push is public at once.** Nothing here may need the private repos (MoodyBot, MoodyCloudRes); citing a MoodyBot run as the source of a finding is fine.
- Plan: `..\docs\LIGHT_PLAN.md` (suite), facts: [docs/FINDINGS.md](docs/FINDINGS.md), test tour:
  [docs/SPIKE_TOUR.md](docs/SPIKE_TOUR.md), ray tracing: [docs/RT_FEASIBILITY.md](docs/RT_FEASIBILITY.md).

## 2. How it works
- **Dials** (`src/lua/moodylight.lua`, FINDINGS 31-37): `room`, `window`, `face`, `shadow` (inside rooms only), `leak` (switch of the first shader, off under cloth and near tents, FINDINGS 45).
  "Inside" = 25 rays around the camera (13 up, 12 to the sides) or the area label `interior` with a roof above (24-25, 28-29), test
  `python tests/test_switch.py`; dials `python tests/test_dial.py`.
- **`Total_Illumination.cfx`** (FINDINGS 38, 39): the change sits in its include `CommonSVO.cfi`, `MlLeak` in the cone trace, screen pass only. The
  build writes the include into the shader, so nothing else sees it. Switch: cvar `e_svoTI_Troposphere_Layer1_Rand` (`SvoTreeSettings4.y`), 0 in
  the game and unused while its atmosphere is off.
- **`HDRPostProcess.cfx`** (MoodyClouds FINDINGS 52, 53): `MlSkyAlbedo` in the metering pass. No switch possible, the pass gets no values. **Only
  one pak can own this file**: MoodyLUT's shader step and lit storm clouds want it too and would have to go in here.
- **Source**: `work/CommonSVO.cfi`, `work/HDRPostProcess.cfx` (git-ignored) -> `python -I tools/make_patch.py` -> `src/shader/*.patch.json`.
  Values: `ML_LEAK_*`, `ML_SKY_*` in the tuning blocks.

## 3. Build and test (game closed)
- Release: `python -I tools/build.py` (~25 s; pak, Lua mod, `dist/MoodyLight-<version>.zip`), `--zip-only` after a change of texts or Lua, `--from-work` / `--set ML_X=v` for tests (no zip), `--install` the pak. `VERSION` =
  `src/lua/mod.manifest`, `## <VERSION>` in `CHANGELOG.md`. Play build (adds the F7 key): `python -I tools/play.py install` (Lua mod, pak and its line
  in `pak.cfg`) or `remove`. `moody pak enable|disable light` switches the pak alone.
- `tools/light.ahk`: F7 on / off, a click-through marker top right for 4 s after every change (inside / under a roof / outside / off / forced, read
  from `kcd.log`), Shift+F7 shows it again. "under" = a roof without walls, the light treats it as outside. `mi_why` says what the switch sees.
- `tools/tour.py` / `tour.ahk`: live switching and measuring through MoodyLab's MoodyShot (OBS PQ recordings).
- After every pak change the user-cache binaries `total_illumination@*` and `hdrpostprocess@*` have to go (install does it).
