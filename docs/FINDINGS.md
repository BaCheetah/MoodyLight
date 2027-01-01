# MoodyLight — Findings

✅ = confirmed, ❓ = not yet seen in game. Cause analysis and tone-curve numbers: MoodyLUT `docs/FINDINGS.md` §26.

## 1. User's dark interiors ✅ (2026-12-20, 3 F10 shots, MoodyLUT 1.55, taken back to the game's curve with the model)
| shot | place | below 0.05 nits: 1.55 / 1.35 / game 1.10 | median |
|---|---|---|---|
| 17:02:39 | panelled room, 13.8 h, rain | 62 / 40 / 17 % | 0.029 / 0.074 / 0.165 |
| 17:11:19 | hall with tables, 14.2 h | 29 / 6 / 0 % | 0.125 / 0.241 / 0.427 |
| 17:11:58 | same hall, dark half, 14.4 h | 63 / 44 / 18 % | 0.025 / 0.065 / 0.147 |

- Only the 17:02 shot comes with the user's complaint; the other two are without a comment.
- `System.IsPointIndoors` says **false** in all three rooms: no use as an indoor switch. (The area label `interior` is another call, not checked here.)

## 2. Occlusion without black corners ✅ offline, in game: §5 (2026-12-20)
- The light pass takes `saturate(1 - 2.3 a)^2` of probes and voxel GI. The SSDO pass writes `a`, so any response can be set there.
- Mode 3: `exp(-4.6 a)`, same slope for weak occlusion, never zero. Mode 4: horizon-based occlusion (Jimenez et al. 2016), 2 directions x 4 steps x 2 sides,
  reach 1.2 m, 4x4 pattern for the game's own 4x4 filter. Both with a bounce term `v / (1 - 0.35 (1 - v))`. The direction part for direct light stays the game's.
- Check of the maths on a ray-cast scene (`notes/ao_model.py`): open wall 0.99 (theory 1), beside a 90 degree edge 0.54 (theory just above 0.5). Room with furniture,
  light left at the darkest 1 % / 5 %: game 0.20 / 0.39, mode 3 0.43 / 0.58, mode 4 0.56 / 0.69. The scale of the game's radius in this model is assumed.
- ShaderCacheGen: 15 s, no shader errors, `ssdo_sampling_ps` built in all three flag combinations. The game was running meanwhile; the mod tools' shader is back to vanilla.
- ❓ The change touches the whole `DeferredShading.cfx`: the game may recompile all its `deferredshading@*` programs at the first start.

## 3. Switching live ✅ (2026-12-20)
- MoodyShot runs `moodyshot_in.lua` as Lua, so values can be read and set without a restart or an extra mod. Read in the running game: `r_ssdoAmountAmbient` 2.3,
  `e_svoTI_IndoorSkyMultiplier` 0.2, `e_svoTI_IndoorSunMultiplier` 0.3, `e_svoTI_DiffuseAmplifier` 1, `r_ssdoFadeoutBegin` / `End` 2000 / 4000.
- The dev shader reads its mode from `r_ssdoFadeoutBegin` (2001 + mode) and the strength from `r_ssdoFadeoutEnd` (4000 + %); as fade distances these values change nothing within 2 km.
- Writing works for all of them from Lua (read back = wanted, no -devmode). After a bot load MoodyShot's timer stood still; `MoodyShot.Arm()` starts it.

## 4. What lights the dark corners ✅ (2026-12-20, MoodyBot, pool copy of the user's save, 13.8-14.6 h, MoodyLUT 1.55, 8 s per step, OBS PQ)
Median change of the pixels that are below 0.05 nits at the start / of the brightest 10 %. Start against start again: 0.92-1.02 / 0.85-1.06 (flames), so
single steps under about 10 % mean nothing.

| change | panelled room | hall, dark half | hall |
|---|---|---|---|
| no SSDO on ambient light (upper bound) | 1.38 / 1.07 | 1.29 / 1.04 | 1.46 / - |
| SSDO amount 1.6 / 1.2 instead of 2.3 | 0.98 / 1.02 | 1.17 / 1.09 | 0.94 / 1.18 |
| indoor sky and sun 1.0 instead of 0.2 / 0.3 | 1.20 | 0.94 | 1.04 |
| the same at 10 | 1.24 | | |
| bounce light (`e_svoTI_DiffuseAmplifier`) x 0 / x 1.5 / x 3 | 0.48 / 1.13 / 1.86 | - / 1.36 / - | - / 1.29 / - |
| sky light x 3 | 1.11 | | |
| lamps in the bounce light x 4 (`e_svoTI_PointLightsMultiplier`) | 1.50 | | |
| MoodyLUT 1.45 / 1.35 | 1.86 / 3.01 | 1.99 / 3.26 | 1.59 / 2.58 |

- **The indoor multipliers do next to nothing in these rooms.** Likely reason ❓: the engine does not count them as indoors (`System.IsPointIndoors` false for player and
  camera). The first explanation of MoodyLUT §26 (bounce light cut to 20 %) is therefore wrong for these rooms.
- The area label `interior` (`XGenAIModule.IsPointInAreaWithLabel`) is **true** in the hall: usable as an indoor switch.
- Simply lowering the SSDO amount does little. The tone curve moves most, but lifts everything dark alike.
- Last two steps of the hall run unusable: the view had turned.

## 5. The shader in game ✅ (2026-12-20, dev pak, same places)
- Starts normally (78 s to gameplay), the game compiled the 45 `deferredshading@*` programs itself, picture intact. The first seconds after loading are the fade-in, not an error.
- **The pak alone changes nothing:** mode 0 against the run without the pak, panelled room: below 0.02 / 0.05 nits 41.0 / 60.2 % against 41.5 / 59.7 %, median 0.031 both.

| step | panelled room dark / bright | hall, dark half | corner crop: p10 nits, contrast p90 / p10 |
|---|---|---|---|
| game | 1.00 / 1.00 | 1.00 / 1.00 | 0.0012, 90 |
| no occlusion (bound) | 1.43 / 1.01 | 1.30 / 0.99 | 0.0036, 35 |
| no ambient light (bound) | 0.57 / 0.82 | 0.39 / 1.03 | |
| mode 3 | 1.20 / 1.06 | 1.07 / 0.95 | |
| mode 4 | 1.26 / 0.99 | 1.18 / 0.96 | 0.0025, 52 |
| **mode 4 + bounce light x 2** | **2.03 / 1.18** | **2.00 / 1.04** | 0.0045, 47 |
| mode 4 + MoodyLUT 1.45 | 2.26 / 1.31 | 2.00 / 1.05 | 0.0050, 36 |
| all three | 3.42 / 1.43 | 3.59 / 1.21 | 0.0086, 31 |

- The new occlusion alone brings the corner back (p10 doubled) but the room only a little. With twice the bounce light the dark parts double, the bright ones hardly move and the contrast in
  the corner stays higher than with a milder tone curve.
- Bounce light x 2 is global: outdoor and night controls in §6.

## 6. Controls: outdoors and night ✅ (2026-12-20, same save; lane in Kuttenberg 14.5 h and 22.5 h, panelled room 22.5 h)
| step | lane by day: median nits | lane at night: median | panelled room at night: dark / bright |
|---|---|---|---|
| game (start / end of the run) | 9.9 / 10.2 | 0.051 / 0.028 | 1.00 / 1.00, end 0.76 / 0.64 |
| mode 4 | 12.1 (+22 %) | 0.046 | 0.94 / 0.73 |
| mode 4 + bounce light x 2 | 16.4 (+65 %) | 0.125 | **1.12 / 0.85** |
| mode 4 + MoodyLUT 1.45 | 12.0 | 0.077 | 1.74 / 0.92 |

- **In the room the night stays dark** with the new shadow and twice the bounce light (there is hardly any light to bounce), by day the corners come back. A milder tone curve lifts the night room as well.
- **Outdoors both must stay off**: shade and night street get much too bright. So the effect has to be tied to indoors. The area label `interior` is true in the hall and in the panelled room.
- The night runs drift (moon, clouds, flames): start against end 0.62-0.76. Only the large differences count.
- Handback 17:56: clean, saveguard 33 unchanged, pak and the 45 recompiled shader programs moved aside, the former ones back.

## 7. The label `interior`, read offline from the level data (2026-12-20, game closed; to be checked in game in night 14)
- Source: `objects_mission0.xml` (`TriggerArea` and `AreaUnion` with `Label`; a union hands its label to its `area_union_member` areas) and the
  polygons in `triggerareas.fubar` (u32 version, hash, count; per area u64 guid, f32 height, u32 n, n x 3 f32; guid = XML guid with its three parts reversed).
- The model agrees with all places tested in game so far: panelled room and hall inside (both only through a union), lane and cave outside.
- (Without the quest layers, corrected in §9.) Labelled areas: Kuttenberg map 1333, Trosky map 301, **monastery map only 20**. Beds inside a labelled area: 88 % / 88 % / **11 %**;
  stashes 70 / 59 / 25 %, fireplaces 60 / 44 / 11 %. So the label misses most of the monastery, and by the beds about one room in eight elsewhere
  (bath house and bandit camps 0 %; some of those are tents or open air). No cause for the single misses looked up, except two sheds with the typo `iinterior`.
- Consequence for the switch: missing label = the game's picture, i.e. no harm, but no effect in the monastery. An own list of areas would be needed there.
- Dev dial trap: `r_ssdoFadeoutEnd` 4000 (0 %) reads as full strength, and with the start values the dev pak runs mode 4 everywhere.

## 8. Play build for the user ✅ (2026-12-20, 18:05-18:13, `tools/play.py`, pak `mid` `8e8dd860`)
- The switch (`src/dev/moodylight_inside.lua`) as a mod: hall on, lane off, panelled room on, key F7 (`tools/light.ahk`) off / on, all read back in game.
- **`e_svoTI_DiffuseAmplifier` reads 0 until a level is loaded** (1 afterwards). A start value taken at script load switched the bounce light off everywhere; now it is read at the first gameplay start.
- With the dev pak the start value 2000 of `r_ssdoFadeoutBegin` means "new shadow on" (`ML_MODE` 4): "off" has to write 2001. Done in the play build and, since then, in `mi_off` of the dev file (not yet run in game).
- MoodyShot did not answer after bot loads (its timer stays the one from script load); keys therefore go through an own file.
- Not tested: a load from the game's menu, quest scenes, dream sequences, long play.

## 9. Rain sound indoors: an empty field in the level, fixable from Lua ✅ (2026-12-20, 19:28-19:45, user's running game)
- User report: in one room the rain gets louder when you walk in from under a roof. Place: bath house in Kuttenberg (`kkut_city_chmelna_05_bathhouse`), F10 shots 19:28:47 (loud), 19:32:46 (half), 19:32:54 (muffled).
- **"Inside" is several independent things**: the area label `interior` (crime / AI, our light switch), the audio zones (below), and `System.IsPointIndoors` (false at all three places, also in the muffled room).
- **Rain damping = audio zones**: entity `AudioAreaAmbience` + linked `AreaShape`; its property `audioEnvironmentEnvironment` names an entry of `Libs/GameAudio/g_environments.xml`, whose `environment_indoor` `max_param_value` is the strength (0 to 5; rooms mostly 1, gates 0.5, arcades 0.3). Bath house: room 2 and 3 = 1, gate = 0.5, **room 1 = empty**. The three shots lie in exactly these zones. `1051_kh_bathhouse1` exists and is used by two other houses, so this is most likely an oversight.
- **Fix in Lua, measured** (`notes/sound/ab_live.py`, OBS sound, same spot, rain 0.14): `e.Properties.audioEnvironmentEnvironment = "1051_kh_bathhouse1"; e:OnPropertyChange()` → 2-8 kHz from 27.4 to 8-14 dB (about -18 dB), 8-16 kHz about -25 dB, within 1 s. Leaving the house afterwards: gate 19-24, outside 28 dB = full rain again (`listen.py`). The user confirms both by ear (19:45). One run, one room.
- **Trap: never take the environment out while the player is inside.** The first test did (`SetAudioEnvironmentID(INVALID_AUDIO_ENVIRONMENT_ID)` in the room); afterwards the user had no rain sound outside at rain 0.143, also after loading a save. Probable cause: the old environment is never set back to 0 (not proven). Loading did not help, a restart of the game (19:41) did; whether `player:SetCurrentAudioEnvironments()`, run before it, helps is not known.
- The game is silent without focus (`wh_snd_ignore_focus` 0): sound recordings need the game in front.
- **How often** (level data of all maps incl. quest layers, `notes/sound/audit.py`, `cover.py`): 17 zones named after a house, shed, cellar or gate have an empty environment and no sound (16 Kuttenberg map, 1 Trosky map `ttkc_village_2_tavern_s2`). Much more often a labelled room has no zone of its own, only the one of the town around it: about 400 of 1412 labelled areas on the Kuttenberg map and 78 of 314 on the Trosky map. Coarse: mines and camps are included, closed houses not sorted out, nothing checked in game. The mod, the full list (23 empty zones, six of them with a default name) and the count per place are in MoodySound (`..\MoodySound\docs\FINDINGS.md`).
- The level has to be read with its `layers/*.xml` (zip headers use backslashes, Python's `zipfile` refuses them without a patch of `orig_filename`). §7 read only `objects_mission0.xml`: with the layers there are 1412 / 314 / 20 labelled areas instead of 1333 / 301 / 20, and the bath houses, 0 % there, do have the label.
- Open: rooms without a zone. Ideas, none tested: give the town's zone a room environment while the label `interior` is true and no damped zone is active (has to be taken out again, see the trap: go through an environment with strength 0 instead of none), or move / spawn a zone.

## 10. The label `interior` in game = the offline model (2026-12-21 01:14, night 14, Kuttenberg map)
- `label_check.py` (MoodyBot `notes/night14`): 404 points spread over the map, the player put on each, `XGenAIModule.IsPointInAreaWithLabel(pos, "interior")`
  read in game: **404 of 404 agree with the offline model** (polygons of `triggerareas.fubar` + objects_mission0.xml + the quest layers), 235 inside, 0 errors.
- So the offline model can choose test places and count coverage without the game. Trosky and the monastery map are not checked yet.
- Scouting of 16 places (four headings each, 13 h): 13 read inside; false at the open shelter below the mines, the Certovka bath tent
  and its camp tent, and at the Bylany bakery spot (it stood at the door). The open shelter and the tent are the outdoor controls of the L5 tour.

## 11. Bright parts: the play build lifts them by 10-30 %; the bounce light does it, not the shadow (2026-12-21 01:25-02:57, night 14)
User after playing the play build (`mid` + new shadow + bounce light x 2 inside): "looked good, but I think it also hit
bright areas a little". Measured with a tour per view (`tools/tour.py` tours `bright` / `win`, MoodyBot
`experiments/light_tour.py`, OBS PQ recording, 8 s per step) and MoodyBot `notes/night14/bright_eval.py`: 3 frames per
step, regions from the game's picture (dark = below 0.05 nits, lit = brightest 2 % and every pixel above 1 nit), each
step divided by the line between the first and the last step (both the game's look) to take out sun, cloud and people
drift. The drift alone is 0.7-1.3 in most views, up to 0.2-3.6 in a few (sun through a door, a flickering fire):
differences below ~10 % are noise.
- **Play build, 13 h, 13 indoor views**: dark parts x1.6-3.5, **lit parts x1.08-1.34** (median ~1.2). The user's eye was right.
- **New shadow alone (bounce x1)**: dark x1.17-1.76, lit x1.0-1.1. Each bounce step (1.25 / 1.5 / 1.75 / 2) adds to both;
  at x1.25 lit is already 1.05-1.3.
- **At night (21:45)** every step stays near the game: panelled room dark 0.95-1.19, lit 0.83-0.99; candle tavern
  dark 1.3-1.55, lit 0.91-1.0. There is little light to bounce.
- **Shader shapes at bounce x1** (6 key views, mean of 5 indoor ones; one restart per pak):

| pak | change | dark | lit |
|---|---|---|---|
| `mid` (play build pak) | ML_BOUNCE 0.35, ML_POWER 1.2, ML_RADIUS 1.2 | 1.35 | 1.04 |
| `b50` | ML_BOUNCE 0.5 | 1.43 | 1.01 |
| `b50p10` | ML_BOUNCE 0.5, ML_POWER 1.0 | **1.46** | **0.97** |
| `p10` | ML_POWER 1.0 | 1.46 | 1.04 |
| `r06` | ML_RADIUS 0.6 | 1.42 | hall 1.55 (lit band in the hall) |
| `b70` | ML_BOUNCE 0.7 | hall unusable (drift 3.6) | - |

  With bounce x1.25 `b50p10` gives dark 1.75, lit 1.07. More light between the walls (shader) lifts the corners
  without the lit parts; more bounce light (cvar) lifts both.
- Outdoors (open shelter below the mines, label false) the shader variants lift the shade x2.2-3.1: the switch by the
  label stays a must.

## 12. Night-14 winner: pak `b50p10` + bounce light x1.15 indoors (2026-12-21 03:19-04:05, night 14)
- Tour `win` (pak `b50p10` = ML_BOUNCE 0.5, ML_POWER 1.0; bounce x1.0 / 1.1 / 1.15 / 1.25) on the same 15 views, 13 h and 21:45.
  Median of the 13 indoor day views (dark / lit, drift-corrected, §11):

| build | dark | lit |
|---|---|---|
| play build (`mid`, bounce x2) | 2.5 | 1.26 |
| `b50p10`, bounce x1.0 | 1.53 | 1.04 |
| **`b50p10`, bounce x1.15** | **1.59** | **1.06** |
| `b50p10`, bounce x1.25 | 1.71 | 1.16 |

  At night all steps stay close to the game (panelled room 1.01-1.06 / 0.87-1.04, candle tavern 1.08-1.10 / 0.88-0.95).
- **Blind review** (sheet per view: game, play build, winner at x1.15, shuffled per row, one exposure per row):
  - Fable: best = winner 8, game 4, play build 3 of 15; "most lifted" = play build 10, winner 5, game 0 (agrees with the
    numbers). The most-lifted version "lifts the midtones of whole walls, plaster and planks turn pale grey, lamp pools
    and window light lose their contrast"; the middle one "keeps the dark mood, corners gain some texture".
  - agy Gemini Hydrogen (Carbon not offered any more): picked the middle column as "most lifted" in 13 of 15 rows and
    the unchanged game 3 times, which the numbers rule out: a position bias, not used.
- Winner: **`b50p10` (`6d481cb0`) + bounce x1.15**, installed for play at the end of night 14. The corners gain about
  half of what the play build gave (x1.6 instead of x2.5), the lit parts stay within the noise (x1.06 instead of x1.26).
  The previous play build stays in MoodyBot `notes/night14/paks/mid`.

## 13. The inside switch with the winner (2026-12-21 05:20, night 14, play mod + pak `b50p10`)
MoodyBot `notes/night14/inside_test.py`: hall (label inside) <-> lane (outside) three times, cvars read every 0.25 s.
- In: `r_ssdoFadeoutBegin` 2005, `r_ssdoFadeoutEnd` 4100, bounce 1.15 reached after 2.8 / 3.7 / 4.8 s (poll 2 s + fade 3 s).
- Out: 2001 / 4001 / bounce 1.000 at the end of every jump (the fade weight ends at 7e-8, not exactly 0: harmless, the
  shadow switch rounds it to the game's shadow).
- `mi_off` inside gives the game's values (2001, start bounce), `mi_on` the new shadow again. No `[MoodyWeather]` or
  `[MoodyLight]` error line in `kcd.log` during the test.

## 14. Release path: `ML_LIVE 0` would lose the inside switch (2026-12-21, night 14 F6, no build)
- With `ML_LIVE 1` the shader reads its mode and strength from `r_ssdoFadeoutBegin` / `r_ssdoFadeoutEnd` (dial 2001 + mode,
  4000 + strength); the Lua switch writes them by the `interior` label (§13). With `ML_LIVE 0` the shader uses `ML_MODE`
  everywhere: the new shadow would also run outdoors, where §6 / §11 showed it lifts the shade x2-3.
- So a release needs one of: (a) keep the dial (`ML_LIVE 1`), with the two `r_ssdoFadeout*` cvars on the look whitelist
  (read at start, given back on off) and the bounce cvar as now; (b) an indoor signal inside the shader (none found:
  the SSDO pass has no indoor flag); (c) accept it everywhere, which §6 rules out. (a) is the only working path today:
  a user decision, since the dial reuses two vanilla SSDO cvars for a new meaning.

## 15. Label on the other maps, and the cave (2026-12-21 09:23-09:33, night 14 X5 / F3)
- `label_check.py`: monastery map (`klaster`) 200 of 200 points = offline model (22 inside); Trosky map 295 of 300
  (98.3 %, 132 inside in game, 137 in the model). The 5 differences are all in the quest layer
  `tsem_semin/studFarm/series_fortress/intact` (the model counts that layer, the game state of this save does not have
  it active): layer state, not a model error.
- Cave near Malesov (pool `cave`, MoodyBot FINDINGS §45): the label `interior` is false there, so the switch leaves the
  cave as the game has it. Forced (tour `win`, pak `b50p10`, four views) the change stays within the drift
  (dark 0.92-1.29, lit 0.88-1.19, drift 0.85-1.22): the torch light dominates, the new shadow adds little.

## 16. Second pass and dawn / dusk (2026-12-21 09:36-10:07, night 14 F7 / F1)
- Paks `b70p10` (ML_BOUNCE 0.7, ML_POWER 1.0, `5929efa3`) and `b60p09` (0.6 / 0.9, `9d85fb94`), tour `win` on 6 indoor
  views at 13 h. Median dark / lit: `b70p10` at bounce x1.0 1.68 / 1.08, at x1.15 1.57 / 1.09; `b60p09` at x1.0 1.63 / 1.09;
  the winner `b50p10` at x1.15 (§12) 1.6 / 1.08. The steps scatter by ±0.15 between views and takes: no candidate beats the
  winner, the winner stays.
- Worth keeping for a release: `b70p10` at bounce x1.0 gives the winner's lift **without touching `e_svoTI_DiffuseAmplifier`**
  (one cvar less on the whitelist, §14).
- Winner at dawn (06:30) and dusk (19:30), panel room / hall / bakery: dark 1.05-1.45, lit 0.79-1.17 (drift 0.75-1.12); the
  bakery at dusk lost its sun during the tour (drift 0.01), not usable. No sign of a lift at the light changes.

## 17. MoodyLUT's lighter steps against the light shader (2026-12-21 10:59-11:33, night 14 F5, pak `b50p10` 6d481cb0)
- Tour `lut` (`tools/tour.py`), 15 views by day (13 h, 13 inside + 2 controls), 4 at night (21:45), MoodyLUT 1.0.0-unreleased
  in the game at its base depth 1.55 (`r_HDRTonemappingShadowWH` 1.67); the tour sets the steps' ShadowWH directly
  (1.40 = 1.49, 1.30 = 1.37). Numbers: median change of the pixels below 0.05 nits (dark) / of the brightest 10 % (lit).
- Median over the 13 inside views by day, dark / lit: winner **1.86 / 1.00**; MoodyLUT 1.40 **2.04 / 1.06**; MoodyLUT 1.30
  3.20 / 1.04; winner + MoodyLUT 1.40 3.14 / 1.13. Drift (game shadow again vs first): dark 0.83-1.48, lit 0.63-1.13.
- At night the winner hardly lifts (panel room 1.04, tavern 1.26; the night room stays dark as in §6), MoodyLUT 1.40 does
  (panel 2.17, bakery 2.85, tavern 1.81): the curve lifts every dark pixel, inside and outside, day and night; the
  winner only lifts what the corner shadow took and only inside.
- So both reach about the same corner gain by day; MoodyLUT 1.40 also lightens nights and outdoors, which the user
  wanted dark. A look question for the user: HDR10 clips of every view (blind A-D) were sent 2026-12-21.

## 18. Sample patterns 1 x 6 and 3 x 3 against 2 x 4 (2026-12-21 11:25-11:53, night 14 F4)
- Paks on top of the winner (`ML_BOUNCE 0.5`, `ML_POWER 1.0`): `s1x6` (`ML_SLICES 1`, `ML_STEPS 6`, `f4a092c7`) and `s3x3`
  (3 / 3, `5ac9791c`) against the winner's 2 x 4 (`6d481cb0`); tour `pair` (game shadow, new + bounce x1.15, twice) on 8
  inside views at 13 h, one launch per pak.
- Median dark gain (mean of the two takes): 2 x 4 **1.69**, 1 x 6 1.55, 3 x 3 about 1.57 (one hall take 4.04 with a person
  walking through). Lit parts 0.7-1.45 for all three, the same per view. Inside the scatter between views and takes
  (±0.15-0.3): no pattern lifts or keeps the lit parts better. Look (noise, blotches, crawl): HDR10 clips sent to the
  user 2026-12-21, blind A-C. Without a look verdict the 2 x 4 stays.

## 19. Faces at dialogue distance (2026-12-21 10:53-12:04, night 14 F2, pak `b50p10` 6d481cb0)
- MoodyBot `notes/night14/faces2.py`: people standing still inside (label `interior` at their position), a free camera
  0.9 m in front of the head (`GetBonePos("Bip01 Head")` returns nothing in the release build: head = position + 1.62 m),
  tour `pair`. Usable: 3 of 6 (a hooded, bearded trader at Pritoky farm, a seated woman in the Miskovice smithy, one from
  behind). The other three looked at a wall: the entity direction does not tell where a person using a seat or a work
  place faces. A first try (player put 1 m in front, outdoors) gave no faces at all.
- Numbers (two takes): trader dark 2.6 / lit 1.6, woman 2.5 / 0.9-1.0, the rest 1.2-2.2 / 1.0-1.3. Close up, the face
  itself counts among the lit pixels: on the trader the new shadow lifts eye sockets, cheeks and forehead (it was
  darkened by the corner shadow, lit only by bounce light). By eye (enlarged stills): no halo round the head, no dark
  rim at hood or beard, the face reads more clearly. The user's look verdict: HDR10 clips sent 2026-12-21.

## 20. The winner is the patch default now (2026-12-21 12:10, after night 14, game closed)
- `work/DeferredShading.cfx`: `ML_BOUNCE` 0.35 → 0.5, `ML_POWER` 1.2 → 1.0, then `tools/make_patch.py` (2 lines of the
  patch changed; the old patch and work file are in `notes/pre_winner/`).
- `tools/build_dev.py --reset --no-install` from the patch against the installed winner pak `6d481cb0`: same 4 entries,
  everything equal except `deferredshading.cfxb`, 90 bytes in 45 two-byte runs = ShaderCacheGen's per-run stamps (suite
  CLAUDE.md §5). The patch builds the winner.

## 21. A room without the label: Ratajice fortress council hall (2026-12-21 18:22-18:28, the user playing)
- User: "no difference with F7", standing inside (screenshot: panelled hall with a chandelier). Log: the switch toggles
  every time (`status: on/off`) but reports `inside false` at 1439.4 3822.0 125.1 (Kuttenberg map); the offline label
  model (`polys.hit`) agrees: no `interior` area there. `mso_here` there: zones `krat_fortress_M37a_rada_AAA` (no
  damping), `krab_fortress_main_AAA` (`1060_rab_fortress_main`), `krat_fortress_AAA` (no damping).
- So the label misses whole rooms the player knows (quest location M37a); the light stays off there. A second signal is
  needed before a release: the room's own audio zone (`*_M37a_rada_*`, one per room in fortresses and towns), or a
  list of known rooms. Workaround while playing: `mi_force in`, back with `mi_force auto`.
- User verdict 2026-12-21 18:36 (forced in / out in the council hall, playing): the light "richtig gut", the 3 s fade
  in is visible; more impressions while playing. The switch, not the light, is the open part: night-15 brief
  `MoodyBot/reports/night15/BRIEF_inside.md` (spike every inside signal).

## 22. The user's blind verdicts on the review clips (2026-12-21 19:05-19:24, rating page, phone; key `MoodyBot/notes/night14b/phone/key.json`)
- **F5 by day** (best of four per view; 13 inside views + 2 controls): game shadow 3 inside (+ both controls, as it should
  be), MoodyLUT 1.40 alone 5, winner alone 3, winner + MoodyLUT 1.40 2. **At night** (4 views): one each. No single way
  wins: the lighter MoodyLUT step (with or without the light) 7 of 13, the light shader (with or without 1.40) 5 of 13;
  the preference changes with the place. Supports both: the light for corners, the user's own depth via `ml_shadows`.
- **F4**: 3 x 3 three times, 1 x 6 twice, 2 x 4 twice, one view undecided (the mill: "the fire is out in A and B", the
  takes were separate launches). Within taste and take noise, as the numbers (§18): 2 x 4 stays.
- **F2 faces: the new shadow worse in 2 of 3** (the hooded trader, the man seen from behind), equal for the seated woman.
  At dialogue distance the lifted eye sockets and cheeks read worse than the game's shadow. Next: keep the game's
  shadow close to the camera (fade the new shadow in with depth, e.g. from ~2 m; the pass has the depth), test on the
  same faces.
- Note on `fort_suchdol2` (user): three of the four pictures show a fully dark band of shadow on the wall in front of
  the houses, "looks wrong, probably the game": they are the frames of steps 0, 2 and 4, the clean one step 1 (frames
  ~8 s apart), so a shadow that comes and goes in time, not a variant. Not followed up.

## 23. First play sessions with the roof rays (2026-12-21 21:33 and 2026-12-22 20:55-22:11, Kuttenberg map; `MoodyBot/notes/inside/marks.jsonl`)
- 20 state lines with `roof n/5`. In and around the Ratajice fortress (1420-1438, 3816-3852) the label never says inside;
  "under" came 10 times there with the nearest hit 0.9-2.6 m above 1.75 m. Second `mso_here` without a label: 1429.9 3823.5 120.0
  (zones `krab_fortress_main_AAA` = `1060_rab_fortress_main`, `krat_fortress_AAA` no damping). Which of the ten are rooms
  and which are wall walks or porches is not known yet: truth points for the night-15 brief.
- Near the 4-of-5 limit the state flips fast (21:04:13 under, 21:04:15 outside; 21:19:34 / 21:19:36; 22:03:22 / 22:03:24): a
  rule made from the rays needs hysteresis.
- **Bug: the switch asks at the player, not at the camera.** In a night quest scene (F10 snap 2026-12-22 21:48:41) the
  camera stood outdoors at 1477.4 3899.6 124.4 while the player was parked in a labelled room at 3169.1 717.2 58.3. The dial
  read full effect (`r_ssdoFadeoutBegin` 2005, `r_ssdoFadeoutEnd` 4100, bounce 1.15), so the room light ran on an outdoor picture;
  the state line before is `inside` at 21:37:56, the next one `under` at 21:48:49. Fix to test: ask at
  `System.GetViewCameraPos()` when it is far from the player.

## 24. What knows that a place is inside: 218 places on three maps (2026-12-23 10:32-10:59, night 15 I0 / I1)
MoodyBot `notes/night15/` (`points.py`, `probe.py`, `evalsig.py`, `tune.py`). Places = where the game itself puts people and beds
(a third drawn at random, the rest where the offline signals disagree, outdoors next to houses, camps, the Ratajice fortress, the user's
marks). At each one all signals were read and three pictures taken (ahead, behind, up); the truth was judged on the pictures only, before
any signal was looked at: 72 closed rooms, 99 open air, 29 under a roof with open sides, 9 closed tents (1 unclear, 8 lost their picture).

| signal | rooms found | open air wrong | under a roof | tents |
|---|---|---|---|---|
| label `interior` (the switch until now) | 38 of 72 | 2 of 99 | 2 of 29 | 4 of 9 |
| `System.IsPointIndoors` | 0 | 0 | 0 | 0 |
| sound zone with a damping value around the listener | 45 | 5 | 1 | 4 |
| env probe box below 4000 m3 around the head | 65 | 5 | 8 | 7 |
| roof: 4 of 5 rays up hit ("under" since 2026-12-21) | 72 | 13 | 26 | 9 |
| 13 rays up: at least 12 hit | 72 | 1 | 15 | 9 |
| **13 up >= 12 and 12 to the sides >= 11 (20 m)** | **71** | **0** | **5** | **8** |
| **the same, or label with 4 of 5 roof rays** | **72** | **0** | **7** | **8** |

- On the plain random sample (33 rooms, 17 open) the label finds 25 rooms, the rays all 33; the table above is harder on the label than an
  average walk, because places were drawn where signals disagree.
- **The rule holds on a map it was not chosen on**: picked without Kuttenberg 45 of 48 rooms and 1 of 63 open places wrong, without Trosky
  11 of 12 / 0 of 33, without the monastery 11 of 12 / 0 of 3.
- **The eight places whose pictures were lost, taken again the same day** (14:13, judged after the rule was fixed): 7 rooms and 1 open place, all right.
  All 217 judged places: rays or label with roof 79 of 79 rooms, 0 of 100 open places; the label alone 45 and 2.
- What the label misses: the whole Ratajice fortress, the monastery (refectories, dormitory, infirmary, church), a mine house, single
  houses and workshops. Its two false alarms are a burnt ruin and a rock overhang; both lack a roof, so "label and roof" drops them.
- Fewer rays do worse: 5 up + 6 sides miss 4 rooms, 9 up + 6 sides miss 1 and take 8 porches.
- Closed tents read as rooms. Fine for the light, wrong for the rain sound (cloth): the rain fix needs the roof's material.
- `ent_static` rays only see what is loaded around the player; a camera far away from him gets no hits = outside.

## 25. The new switch in game (2026-12-23 11:17-11:22, night 15 I2, hotloaded, Kuttenberg pool save)
`MoodyBot/notes/night15/switch_test.py`; the switch now asks at the camera, rays + label with roof, doorway memory (in at 12 up / 11 sides,
out below 10 / 9, since corrected, see the last point), command `mi_why`.
- **Places**: 8 of 8 closed rooms inside with full weight, the council hall and the fortress rooms (no label) among them; 4 of 4 open places
  without the light, two of them under deep eaves read "under". A roofed yard, a gate niche and a lean-to read inside, as in §24.
- **Doorways**: the camera moved through five doors in 0.5 m steps, out and back: one change per way (with one "under" step in between at
  four doors), no flicker. The change comes 0.5-1 m outside the door, on the way in at the door or the first step behind it.
- **Quest scene** (bug of §23): player in the hall, free camera outdoors 80 m away: outside, weight 0; back at the player: inside again.
- **Cost**: one look (30 rays + label) 0.16 ms, every 2 s.
- **Roof material** (`hit.surface`, `System.GetSurfaceTypeNameById`): houses `mat_wood`, `mat_thatch`, `mat_plaster`, `mat_rock`; tents
  `mat_fabric_items`, one tent type `mat_player_only`. So cloth can be told from a roof (needed for the rain sound).
- **Corrected the same day**: with "out below 10 / 9" a player who stops under deep eaves right after leaving a house stays "inside" (4 of the 99
  open places, found by the rain test: the tower of the Ratajice fortress). Now out below 12 / 10: 0 of 99, and the five recorded doorways
  still give one change per way. Seen in game with the mod installed, not hotloaded (14:12): 5 rooms inside with full weight, 4 places under deep
  eaves straight after a room "under" without the light, the courtyard outside.

## 26. The game's shadow close to the camera, `ML_NEAR` (2026-12-23 13:40-13:49, night 15 F2b, dev pak `b3ff3f30`)
- New tuning value `ML_NEAR` (metres, 0 = off): the game's shadow up to that distance, ours full at twice it. In a dev pak the fraction of the strength
  dial sets it live (`r_ssdoFadeoutEnd` 4100.1 = 1 m), tour `near` in `tools/tour.py`. In `work/` only, not in the patch.
- Seven people at 0.9 m, one launch, same place for all steps; median gain of the dark pixels, new everywhere / 1 m / 2 m / 3 m:
  tavern Grunta 1.75 / 1.69 / 1.45 / 1.19, tavern Miskovice 1.73 / 1.47 / 1.45 / 1.33, mill 2.10 / 1.56 / 1.48 / 1.74. So the fade does what it should,
  and 1 m keeps most of the room's gain.
- **No verdict on faces**: only two of the seven cameras had a face in the picture (farm trader, miller's son), and both move between the steps. Three
  steps of each (game / new / 1 m) go to the user as blind HDR10 clips. 1 m is the candidate, adopted only after the user's look.
- **First clips badly cut** (user, same day): the farm trader ducked out of one panel, and in the mill clip the light was still settling: each panel began
  2.7 s after the switch and the game's eye adaptation needs longer. The user's lean on the mill ("A works best" = new shadow everywhere, not the
  near fade) therefore counts little.
- **Taken again** (15:09-15:20): people chosen on scout pictures, slow motion (`t_Scale` 0.1) so the pose hardly changes, 8 s per step, control step equal to
  the first (x 1.00). Face region, new / new with 1 m against the game's shadow: helper in the mill dark parts x 2.74 / 2.17, bailiff 1.49 / 1.25 (lit
  1.27 / 1.15), hooded trader 1.39 / 1.37. Three blind stills sent (`MoodyBot/notes/night15/phone2/`, key `phone2_key.json`).
- **The user's verdict on these (15:50, blind): the new shadow everywhere wins.** Helper: B = new. Bailiff: A = new. Hooded trader: no winner, "C looks odd,
  not sure why" = the game's shadow (his eyes are shut in that panel, which may be the reason). The near fade was never picked. So `ML_NEAR` is
  dropped: removed from `work/` and the tour (kept in `notes/near_spike/`), the winner `b50p10` stays as it is. This also settles the faces of §22 (worse in
  2 of 3), which came from takes with moving people.

## 27. Play build with the new inside switch installed; timers and loads (2026-12-23 19:05-19:13)
- `play.py install` with the ray switch of §24-25 for the user's play test. In game: three rooms of the Ratajice fortress inside (weight 1), three places outside 0, a closed
  tent inside (as in §25).
- Timer ids start again at 1 when a save is loaded (Indoor Rain Fix FINDINGS §16). The key timer of the play build killed its old id and with it another mod's new timer: now
  it only forgets it. The switch looks 6, 10, 16 and 35 s after a load whether its poll still runs.

## 28. First play session with the ray switch (2026-12-23 21:11-00:08, 151 state lines in `kcd.log`, 7 F10 snaps)
- One long quest night around the Ratajice fortress and in Kuttenberg (22:00 to 6:00, no rain). The fortress rooms without a label read inside.
- **A room it misses: the bathhouse in the Jewish quarter of Kuttenberg.** Gallery and stairs (3235.8 866.5 56.3 and 3236.1 866.8 56.3, marked by the user with F10):
  label yes, walls 12/12, but only 8 of 13 rays up hit (6-9 in other lines): the rays go through gaps in the open roof frame. Judged "outside", so the light faded
  out and back on every walk through the house. The rooms next to it (13/13) are right.
  - **Rule to add**: label, up >= 8 and walls >= 11 = inside. On the 217 judged places of §24 it adds no open place (from up >= 7 on; at 6 a ruin comes in, t004).
- **Flicker in the fortress hall** (z 126.4): 13 times inside -> under with up 13/13 and walls 9/12, back within 2-8 s. The memory lets go below 10 walls.
  - **Rule to add**: while inside, stay inside with up 13/13 and walls >= 9. On the 217 places that touches only places "under a roof" (k007, t030), no open air.
- **False alarm of the timer check**: "timer lost, started again" at 21:14:26, the moment the pause menu closed. Script timers stand still while paused, `os.clock` does
  not, so the poll only looked dead. The restart then forgets a live timer and two polls run until the next load (cost about 0.16 ms more per 2 s, no wrong state).
  Fixed with the two rules in §29.
- Cut scenes report "under" at -3909.4 -4001.7 51.3 (up 5/13, walls 0/12): the camera's parking place, the light stays off there.

## 29. Two rules and the timer fix in the switch (2026-12-24 11:20, not seen in game yet)
- **Label with a gappy roof**: label, up >= 8 (once inside >= 6) and walls >= 11 = inside. **Hall with one more open side**: once inside, up 13/13 and walls >= 9 stays inside.
- On the 217 places: 79 of 79 rooms, 0 of 100 open places, as before. Stepping out of a room straight onto each place (memory "inside"): 1 of 100 open places holds on
  (t004, a ruin with the label), before 0; places under a roof 15 of 29, before 13.
- **Timers**: no `KillTimer` any more, a timer ends itself when its generation is over. A poll that looks dead after a load gets 3 s more before it is started again. A fade
  whose timer is gone starts again at the next poll (before, it stayed half faded).
- `tests/test_switch.py` (lupa): the 217 places as numbers (`tests/places.json`), the walks of §28, load, both kinds of pause, stolen timers. The code of §27 fails 8 of its
  checks, the false alarm of §28 among them; the new code passes all.
- Installed for the user: `moodylight.pak` `91df6bb7` (before `3a3e809f`).

## 30. What "Enhanced Global Illumination" (Nexus 942, file 1.3.3) does, and ideas from it (2026-12-24, read only, nothing measured, nothing taken)
- It is a plain cvar mod for the whole map. Default profile `balanced`: injection x3, propagation x1.5, indoor sun 0.45 (engine 0.3),
  specular 0.5, diffuse cone 4 (engine 8 by its own table). At night (21:00-5:10) it goes back to the engine values. No inside
  switch, no shader.
- **Worth a spike: `e_svoTI_PropagationBooster` and `e_svoTI_InjectionMultiplier` inside only.** Section 4 measured the bounce light
  through `e_svoTI_DiffuseAmplifier` alone, which lifts lit parts with the dark ones. Propagation should act on the light that has
  already travelled, so it may reach corners with less effect on lit parts (expectation from the name, not measured). Both are
  look cvars that survive menu changes (MoodyWeather FINDINGS section 13b). Test: propagation 1.25 / 1.5 against bounce x1.15, dark / lit
  as in section 12, with an eye on light leaks through walls.
- **The game has its own interior light type, `ReflexLight`** (entity script and the help texts in `WHGame.dll`, read offline): a rectangular
  area light with window margins, a colour curve over the day, a share in the bounce light and "affects this area only".
  `e_ViewDistRatioInteriorReflexLights` culls them by distance; `wh_e_ReflexLightDiffuseMultiplier` scales their colour when a level
  loads ("should be 1, last resort"). Not known: which rooms have them, and whether our dark rooms are the ones without.
- More dials nobody has tried here, by help text: `e_svoTI_MinReflectance` (light bounced off very dark surfaces, start 0.2),
  `e_svoTI_PointLightsBias` (unshadowed lamp light in the bounce, start 0). Propagation above 1 "may bring more light leaking".
- All of this is planned: MoodyBot `reports/night18/BRIEF_light_scouting.md` (cvar list: MoodyBot `tools/cvar_scan.py`).
- Not for us (quality cvars, cost frame time): cone width, shadow resolution, light budget, screen space shadow length.
  `r_ShadowsLocalLightsFaceCullingWH` 0 is meant against light leaks; the author calls it untested.
- **Controls without AutoHotkey**: it binds keys from Lua with `System.ExecuteCommand("Bind f6 <command>")` and shows short texts with
  `VisualConsole`; ERVWHDO ships a `Bind` line too. A way to give the release a toggle key; not tried by us yet. It also reads
  its settings from a loose cfg in `Mods\enhancedgi\` with `exec`.
- **Together with MoodyLight**: `e_svoTI_DiffuseAmplifier` and `r_ssdoFadeoutBegin` / `End` are in its reset table. Its reload
  command (`GI_Reload`) and the profile registration at the first load put them back, so our dial could be lost until the next fade.
  In normal play it writes only the cvars of its profiles. Both on = brighter rooms than either intends.

## 31. The dial that makes the shader unnecessary: `e_svoTI_PropagationBooster` (2026-12-25 01:36-03:10, night 18 L1, MoodyBot `experiments/cvar_scout.py`)
Tour per view as in §11-12 (OBS PQ, 6.5-8.5 s per step, start pictures between the steps, cloudless sun at 13 h, inside switch off, values set directly). dark / lit = median
change of the pixels below 0.05 nits / of the brightest 2 % and above 1 nit, against the start pictures around the step.

| step (13 indoor day views) | dark | lit |
|---|---|---|
| new shadow alone (pak `b50p10`) | 1.32 | 1.00 |
| **play build: shadow + bounce x1.15** | **1.57** | **1.10** |
| shadow + propagation 1.25 / 1.5 / 2 | 1.90 / 3.05 / 11.7 | 1.09 / 1.17 / 1.46 |
| shadow + injection 1.5 / 2 / 3 | 1.73 / 1.82 / 2.45 | 1.05 / 1.18 / 1.26 |
| shadow + min reflectance 0.3 / 0.4 | 1.38 / 1.42 | 1.06 / 1.03 |
| shadow + point lights bias 0.1 / 0.25 / 0.5 | 1.37 / 1.36 / 1.46 | 1.03 / 1.03 / 1.04 |

- **Without our shader, only the dial** (9 rooms, 8.5 s per step): 1.3 = 1.54 / 1.06 (the play build in the same run 1.54 / 1.08), **1.4 = 2.06 / 1.08**, 1.5 = 2.03 / 1.14,
  1.6 = 3.27 / 1.23, 1.8 = 3.88 / 1.19. (One of the nine, the mill, is useless: the view turned.)
- **The look is better than the shader's**: the pak draws a **bright line along room corners** (smithy Miskovice, farm Pritoky) and flattens cloth and contact shadows
  (curtains in the tavern of Miskovice). With the dial alone corners, folds and the shade under a bench stay, and the dark side of the room can be read.
- **Outdoors it needs no inside switch** (14 places: forest camp, coal camp, arcade, under roofs, streets, village, mines, vineyard at 13 h, two at dusk, one at night, one under
  overcast): dial 1.4 changes the lit part by x1.04 (median; 0.98-1.27, the most in a narrow street at dusk, where the light comes from the walls), the picture stays the
  game's. The play build's values in the same places: x1.15, up to x1.82 in the forest, visibly greyer. A roofed fencing yard gains like a room (3.08 / 1.19).
- **At night** (21:45, 6 rooms, people walking through, so noisier): dial 1.4 = 1.29 / 1.06, 1.5 = 1.71 / 1.09, 1.6 = 2.10 / 1.29 (white walls turn grey from the
  night sky: too much), play build 1.14 / 1.01. `e_svoTI_PointLightsBias` 0.5 alone 1.12 / 1.04, with the dial no gain; lamps in the bounce x2 no gain. So one dial, 1.4.
- **24 more rooms on all three maps say 1.4 is too much** (07:28-08:13; 10 around Kutna Hora, 8 around Trosky, 6 in the monastery: churches, inns, courts, mines hut, fortresses, bathhouse, mill, scribe, attic,
  refectories, infirmary, dormitory).
  Darker half of the picture / brightest 2 %, median, against clean start pictures (highest lit in brackets): play build 1.73 / 1.10 (1.94), **1.3 = 1.91 / 1.14 (3.02)**, 1.4 = 3.13 / 1.13 (5.29),
  1.5 = 4.09 / 1.30 (8.82). In closed rooms with pale walls the whole wall gets 5 times brighter at 1.4, twice at 1.3. The gain is steep, not even: the help text says the dial controls the
  *fading* of the light on its way through the stored voxels, so above 1 every pass can add light.
- **Measuring fault in these 24 rooms** (found 08:22, own script, not the game): from 04:20 on the pictures reached up to 1 s into the next step (MoodyBot FINDINGS 54). The dial builds up over
  seconds and is hardly touched; the play build switches at once and reads too low here. The 13 / 9 rooms and the outdoor places above (before 04:20) are clean.
- **Clean repeat, 10 rooms around Kutna Hora** (09:26-09:39, a start picture between all steps; darker half / brightest 2 %, median, highest lit in brackets): **play build 2.43 / 1.43 (1.84),
  1.2 = 1.78 / 1.18 (2.39), 1.3 = 2.53 / 1.22 (3.34)**. So 1.3 is as bright as today's build in the dark and lifts the lit parts less in the middle; in small pale rooms (fortress, closed rooms) it
  lifts everything about x3, today's build x1.6. In the church and the Italian Court today's build does more.
- Picture: today's build flattens the wall boards, the hanging cloth and the niche at the door, and draws the bright line in the corner of the smithy; the dial keeps all contact shadows. Blind sheet for the user:
  MoodyBot `reports/night18/blind_light.jpg` (game / today / 1.3, six rooms).
- **It does not build up** (08:19-08:50, each value held for a minute, a picture every 15 s, 5 rooms by day): the light stands after 15 s at the latest and stays (k061 at 1.3: 2.07 / 2.07 / 2.07). In
  closed rooms 1.2 = x1.4, 1.3 = x2.0, 1.4 = x3.0-3.5 over the darker part of the picture; the tavern of Miskovice 1.24 / 1.56 / 2.02. At night with people and torches the numbers jump, no trend.
- **Value: 1.3** (was 1.4 after the first nine rooms). Prototype and compare tour changed; the tour shows 1.4 as "3 new, more".
- Start value 1. The help text warns of light leaks above 1: none seen in the pictures so far.
- **Mod without shader**: `src/lua/moodylight.lua` (§36). Compare tour for the user: MoodyBot `showcase/light_tour.toml` (F7 = today / new, F6 = also with faces and the game).
- **User, blind sheet (2026-12-25 10:45)**: 1A 2A 3C 4C 5C 6A = the game four times, dial 1.3 twice (panelled room and pale fortress room, "very dark corners in the others"), **today's build never**.
  The user doubts the sheet: the rooms look much brighter there than in play. Right: every row was lifted by its own exposure so that differences show, so it says nothing about brightness.
  Brightness is judged in the game only (compare tour, started 10:49).
- **User in the compare tour (2026-12-25 10:54), tavern of Miskovice: "new is darker?"** Two F10 shots from the same spot, look 1 (today) and look 2 (dial 1.3), nits: whole picture 0.031 -> 0.028, so level. But the
  light sits elsewhere: curtain folds 0.015 -> 0.002 (x0.13), under the bench x0.57, shelf corner x0.39, wall at the back x0.78, ceiling x0.79; floor on the right x1.34, under the bed brighter. The
  eye goes to the folds and corners and reads "darker". Picture: MoodyBot `reports/night18/user_tavern.jpg`.
- Smithy: the user sees the white line in the corner of the wall with today's build himself.
- **Contrast (user: "does today's build work against HDR?")**: yes. 10 rooms (`l1g_play`), median: darkest tenth of the game's picture 0.0030 nits, today 0.0144 (x4.8), dial 1.3 0.0053 (x1.8); range between the
  5 % and the 99 % brightness 9.5 / 8.4 / 9.0 stops; picture median 0.064 / 0.130 / 0.153. The shader pays for its light with the blacks, the dial mostly not.
- User, four more places (10:59-11:06, camera poses in MoodyLab `captures/snap/2026-12-25/`): panelled room x3 today better (window light reaches under the table and the chair, some of it lies on the
  wood, the foot of the washstand keeps its edges, with the dial they drown), bakery in Pritoky the dial better in everything (today lights the corner in a broken way). Only the shots of today's build
  were saved: `snap.ahk` drops a second F10 while the first shot still runs (about 6 s).
- The dial needs up to 15 s to settle, today's shader is there at once: a quick F7 shows the dial too dark.
- Idea, not tested together: dial 1.3 with `e_svoTI_SSAOAmount` below 1 (scales the game's contact shadow while GI is on; 0.3 alone gave 1.36 / 1.02 in one room) for softer folds without our
  shader. It acts outdoors too, so that has to be looked at first.

## 32. The game's own window lights, `ReflexLight` (2026-12-25 01:41 offline, 03:46-04:03 in game, night 18 L2)
- **5010 of them** in the level files (3668 Kuttenberg map, 1077 Trosky, 265 monastery), at windows and doors, nearly all "affects this area only", diffuse and bounce factor 2,
  radius about 6 m. 68 of the 79 judged rooms have one within 7 m, all 13 indoor day views of §11 too: **the rooms the user calls too dark are not the ones without**.
- **The game turns them all down**: `wh_e_ReflexLightDiffuseMultiplier` reads 0.56 (help text: "should be 1, last resort"). The entity's own script multiplies it in when the
  light is loaded into its slot, so `OnPropertyChange()` on the lights around the player applies a new value live (40 lights within 30 m, no error, no hitch looked for).
- Day, 8 rooms, dark / lit against the game: off 0.81 / 0.87, reloaded with the same value 1.03 / 1.00, x1.5 1.17 / 1.04, **x2 1.26 / 1.04**, x3 1.37 / 1.00 (blue daylight
  on the floor, too much), their bounce share x3 1.24 / 1.00. At night and outdoors nothing (tavern 21:45: 0.97-1.03).
- Look: directed light from the windows over floor and furniture, contact shadows stay. It reaches less far than the propagation dial (§31).
- **Set once before the level loads it works by itself** (07:44-07:50, boot command `wh_e_ReflexLightDiffuseMultiplier 1.12` = x2, 5 rooms and a lane at 13 h): reloading the lights around the
  player with the same value changes nothing (dark 1.00 / lit 1.01), so every light was loaded with it; against the lights put back to 0.56 the rooms are 1.26 / 1.29 brighter, the
  lane outside is the same picture. No light has to be touched, no timer, no inside switch: one value at game start.
- **Together with the room dial** (10:05-10:26, 10 rooms at 13 h, lights loaded at x2; darker half / brightest 2 % against the game, median, highest lit in brackets): dial 1.3 alone 1.97 / 1.09 (3.71),
  today's build 2.02 / 1.12 (1.71), windows x2 alone 1.26 / 0.94 (1.23), + 1.1 1.51 / 1.11 (1.57), **+ 1.2 1.67 / 1.25 (2.42)**, + 1.3 2.33 / 1.20 (3.50). Windows x2 with 1.2 is the milder mix: directed
  daylight in rooms with windows (tavern 2.42, hall 1.60) and no x3-4 in small pale rooms. Rooms without a window light near by (fortress, inn at k013) get only what the dial gives.

## 33. A key from Lua, without AutoHotkey and without -devmode (2026-12-25 04:42, night 18 L3, real key presses)
- `System.ExecuteCommand("Bind f11 <command>")` works in the release build: before it the key did nothing, after it every press ran the mod's console command once
  (3 of 3). Lower case `bind` and the numpad (`np_5`) work too, also a letter the game may use (`k`); what the game's own action on such a key does was not looked at.
- The profile files (`attributes.xml`, `settings.xml`, `profile.xml`) are the same before and after: nothing is written there.
- Text on the screen needs nothing new: `Game.SendInfoText` as in MoodyLUT (no-break spaces, a digit in front). `VisualConsole` was not tried.
- **After a restart the binding is gone** (0 presses): a mod binds its key at every start and leaves nothing behind when it is removed.

## 34. Faces in dark rooms: the game's three-point light, `r_3PLAverageIlluminanceAttenuationMin` (2026-12-25 06:41-07:04 and 09:39-10:03, night 18, MoodyBot)
- The game lights people with a key, fill and rim light of their own (`r_DeferredShading3PL` 3, "for selected materials"). It is turned down with the average brightness of the last frame; the floor of
  that is `r_3PLAverageIlluminanceAttenuationMin`, start value 0.0015, so **in a dark room this light is practically off**. The other dials of the group (multiplier, gradient, ratio, key direction, mode) then do nothing.
- Smith of Miskovice, 13 h, standing still, camera 1 m in front of him (median of the cheek in nits; the wall behind stays at 0.03): start 0.03-0.05, 0.01 0.05, **0.03 = 0.085**, 0.06 0.105, 0.12 0.46, 0.25 0.71,
  1 = he glows like a ghost. **0.03 makes face, eyes and folds of the coat readable and still looks like the room; 0.06 begins to look lit; from 0.12 on it is wrong.** With the room dial at 1.3 (§31) 0.03 gives 0.114.
- Only people change, never the room. Judged on one face only that stood still in every step (two more, farm Pritoky and tavern Miskovice, moved; nothing speaks against it there). It cannot make the light stronger
  than the game's own full value (help text), so bright scenes stay as they are.
- Picture: MoodyBot `reports/night18/faces.jpg`. In the compare tour it is look 3 ("new + faces").
- **User (2026-12-25 10:45)**: everything above 0.03 is too much, 0.03 is already strong. Test in the game first, finer steps between 0.01 and 0.03 after that.
- Finer steps (11:27-11:34, same man): 0.015 hardly shows, **0.02 is a soft middle**, 0.025, 0.03 clear. Tour look uses 0.02. **Outside at night still open**: of five places three had nobody standing still, in the
  other two nobody was properly in view.
- **Outside at night (2026-12-28, 02:09-02:18, MoodyBot night 21, a townsman of our own put into the dark, 22 h, clear, no lamp near, time as good as stopped): 0.01 does not glow.** Coal camp near Kuttenberg, median of the face in nits, start / 0.01 / 0.03 / 0.1, control in between: 0.010 / **0.019 (again 0.017)** /
  0.052 / 0.28; the ground around him 0.013, the sky 0.021. So with 0.01 his face is as bright as the night around him, you see eyes and beard; with 0.03 it is the brightest thing in the picture, 0.1 is a lit mask. The value of 1.0.0 is right outside too. Beside a torch (street in Kuttenberg, guard and
  townsman) no value but 0.1 shows. One man, one place: in three other places he stood behind something or was not there. Picture: MoodyBot `reports/night21/face_night.jpg` (start, 0.01, 0.03, brightened).

## 35. The middle way: softer contact shadows in rooms, window lights (2026-12-25 11:09-11:43, at the user's own camera places; plans MoodyBot `notes/night18/m1-m4`)
- Why: with the dial alone (§31) the user missed what today's shader does under furniture (light below the table and the chair, edges of the washstand's foot), today's build costs the blacks and draws lines.
- **`e_svoTI_SSAOAmount`** (start 1, "scale down SSAO amount and radius when GI is active") with the dial at 1.3, darkest tenth of the game's picture in nits, washstand / tavern / bakery: game 0.0004 / 0.0011 / 0.0011,
  **today 0.0020 / 0.0036 / 0.0020**, dial 0.0007 / 0.0019 / 0.0018, + shadow 0.7 0.0013 / 0.0033 / 0.0027, 0.5 0.0020 / 0.0044 / 0.0032, 0.3 0.0032 / 0.0065 / 0.0042.
- **The bright line in the smithy's corner is in the game**: light leaks through the wall joint, the game's contact shadow hides it. Line against the wall beside it: today x4.4, shadow 0.3 x5.4, 0.5 x3.3, 0.7 x1.75,
  1.0 x1.4 (dark corner). So nothing below about 0.8.
- **Outside softer shadows only cost black**: 0.7 darkest tenth x1.2-1.6, 0.5 x1.4-2.2, range -0.0 to -0.6 stops, nothing gained. So it needs the inside switch (which exists and needs no engine pak).
- **Window lights x2** (§32) do what the user missed, with the right angles: daylight on the wood beside the window, on the floor and under the table, real shadows. Blacks stay (washstand 0.0009, range 10.3 stops
  against 8.8 today).
- **Mix chosen for the second tour** (11:34-11:39, smithy and tavern; picture median / darkest tenth in nits / range): today 0.039 / 0.0048 / 11.3 and 0.045 / 0.0051 / 9.6; dial 1.3 + shadow 0.8 0.030 / 0.0049 / 12.3 and
  0.047 / 0.0041 / 9.1; dial 1.2 + windows x2 + shadow 0.8 0.039 / 0.0043 / 11.2 and 0.055 / 0.0048 / 8.7. **Corner line at 0.8: x1.25, as with the full contact shadow (today x4.5).** Panelled room and bakery not measured with 0.8.
- Tour looks (MoodyBot `showcase/light_tour.toml`): 1 today, 2 dial 1.3, 3 + shadow 0.8 in rooms, 4 dial 1.2 + shadow 0.8 + windows x2, 5 as 4 + faces 0.02, 6 plain game. Next night: the leak itself (MoodyBot `reports/night19/`).
- **Patches of light in corners** (user, tavern of Miskovice, 11:46): white glow on both walls of the far corner, no window, nearest lamp 4.9 m. Nits: game 1.3, dial 1.3 2.1, windows x2 2.0, today 3.4 (wall beside it about a tenth).
  It follows the room dial and the contact shadow, not the window lights: bounced light leaking through the corner of the house. In the game itself; night 19 looks for the source and a cure.
- **User after the second tour (2026-12-25): look 5 wins ("ich glaube"), faces to be halved again**: dial 1.2, contact shadow 0.8 in rooms, windows x2, faces **0.01** (was 0.02). At the smith 0.01 was hardly
  measurable (cheek 0.046 -> 0.048 nits, dial off); whether it still shows with look 4's light is for the eye. Not built into the mod yet.
- **User (2026-12-25 11:58, look 5 with faces 0.01): "that is it, looks very good everywhere."** His pair at the reeve in the smithy, look 5 against today, nits: picture 0.030 / 0.024, face 0.26 / 0.09, wall 0.057 / 0.044.

## 36. MoodyLight 0.2: engine dials instead of the shader (2026-12-25, `src/lua/moodylight.lua`, installed for play 12:02)
- room 1.2, window x2 (written at the game start), face 0.01, contact shadow 0.8 only inside (the detector of 0.1, faded over 3 s). No engine pak. `mi_off` gives every value back, a dial another mod has set stays alone.
- Tests without the game: `tests/test_dial.py` (24), `tests/test_switch.py` (79 of 79 rooms, 0 of 100 open places; `old` runs 0.1). `python -I tools/play.py build | install [--old]`; 0.1 stays in `src/dev/`.
- **The engine pak must go out of `pak.cfg` with 0.2**: without the old switch its shader is on everywhere (start value 2000 = new shadow on, §14).
- Not looked at in play: a hitch when `mi_on` / `mi_off` loads the window lights within 60 m again (about 40; none reported in the tour), patches of light in corners (night 19), faces outside at night.
- **In the game** (12:03-12:04): window x2 before the level loads, outside shadow 1.00, tavern 0.80, F7 off gives all four values back, F7 on sets them again, no error in the log.

## 37. Where the light in the corners comes from (2026-12-25 12:05-12:12, look 5 as base, 10 s per step, plans MoodyBot `notes/night18/c1_corner`, `c2_hours`)
Patch / wall beside it in nits (ratio), far corner of the tavern of Miskovice at 13 h: start 0.87 / 0.17 (5.1).
- **Mostly bounced sun**: `e_svoTI_IndoorSunMultiplier` 0 (start 0.3, "injection multiplier for sun when camera is indoors") 0.25 / 0.11 (2.3); the sky (`e_svoTI_IndoorSkyMultiplier` 0, start 0.2) 0.62 / 0.16 (4.0).
  By hour: 9 h 0.85 / 0.23 (3.7), 17 h 0.35 / 0.17 (2.1).
- **`e_svoTI_VoxelOpacityMultiplier` is no cure**, against its help text: 2 / 4 / 8 leave the patch (0.54 / 0.61 / 0.69) and darken the room (wall 0.09 / 0.06 / 0.03; ratio 6 / 10 / 20).
- `e_svoTI_InjectionMultiplier` 0.5 halves both (4.7). Room dial 1: 4.6, so our dial does not make the ratio worse. `e_svoTI_Active` 0 changed nothing within 10 s: says nothing.
- Bakery of Pritoky: with look 5 the corner is level with the wall (1.3).
- Candidate for night 19: indoor sun 0.1-0.15 with the room dial higher. Risk: rooms with real sun on the floor lose their bounce too.

## 38. Corner light: how common it is, and why no dial takes it away (2026-12-26 02:15-04:50, night 19 C2 / C3, look 5 as base, MoodyBot `experiments/corner_scan.py`, `cvar_scout.py`)
- **Scan of 68 rooms** (Kuttenberg map, 13 h, clear sky, four sides each, with bounced sun and with `e_svoTI_IndoorSunMultiplier` 0). Patch = smooth area 2.5 times brighter than the wall around it that loses 45 % or more
  without the bounced sun: over 1 % of the picture in **34 rooms** (73 of 272 views), over 3 % in 17 rooms. Worst: attics and log huts (`mines_hut`, `k048`, `k049`), plaster rooms on upper floors (`k060`, `k092`, `k053`).
- **The same light carries the rooms.** Without bounced sun the median view keeps 0.83 of its brightness, one view in ten only half; without sun and sky the attics go to 0.02-0.36. So taking the light away is no cure.
- **Tavern corner** (patch / wall in nits): base 0.43 / 0.135 (3.2), sun 0 0.21 / 0.108 (1.9), sky 0 0.27 / 0.110 (2.4), both 0 0.043 / 0.081 (0.5): the patch is about half sun and half sky, and nothing else.
  Minimum reflectance, kernel spread, screen depth trace, injected portals and a full contact shadow change nothing there (3.1-3.8).
- **Dial pairs against the wall around the patches, room brightness in brackets** (median and range of `k048`, `k049`, `k060`, `k092`, `mines_hut`): sun 0 x0.86 (0.59), sun 0.1 + room 1.3 **x0.94 (1.00, from 0.79 to 1.39)**,
  sun 0.1 + sky 0.1 + room 1.4 x0.87 (0.93, from 0.64 to 1.43), sun 0 + sky 0.1 + room 1.4 x0.87 (0.90, from 0.40 to 1.32), sun and sky 0 + room 1.6 x0.32 (0.99, from 0.04 to 2.27). At equal room brightness the patch stays:
  the dials scale both alike, and what pays for them differs from room to room.
- In the tavern alone sun 0.1 + room 1.3 gives 2.6 and sun 0 + room 1.4 gives 2.2 instead of 3.1. Not worth a dial that turns other rooms dark or bright.

## 39. Where the corner patch comes from, and a shader that takes it away (2026-12-26 04:50-07:10, night 19 C4, prototype only: MoodyBot `notes/night19/svoexp`, never released)
Patched copy of `Total_Illumination.cfx` with `CommonSVO.cfi` written into it, several variants in one build, switched live by a cvar the game leaves at 0. Tavern corner of Miskovice, patch / wall in nits, room = middle of the picture.

| variant | patch / wall | room | darkest tenth |
|---|---|---|---|
| the game's shader, look 5 | 3.1-3.6 | 1.00 | 1.00 |
| light from back faces dropped (the engine's own line, commented out in the source), soft / x3 / x8 | 3.6 / 4.0 / 3.6 | 0.90 / 0.81 / 0.76 | 0.97 / 0.94 / 0.92 |
| propagation rays start at the wall instead of 1.5 voxels along the ray | patch x0.87, its wall x0.84 | 0.94 | 0.95 |
| **only light from voxels nearer than 1.5 m** / only from farther | patch x1.15 / x0.07 | 0.45 / 0.59 | 0.72 / 0.68 |
| near light x0.3 | 1.0 | 0.65 | 0.74 |
| near light x0.3, room dial 1.35 instead of 1.2 | 0.9 | 0.92 | 0.92 |
| **near light limited softly at 0.016 / 0.012 / 0.010 / 0.008 / 0.006** | **1.6 / 1.4 / 1.3 / 1.2 / 1.0** | 0.97 / 0.97 / 0.96 / 0.93 / 0.91 | 1.00 / 0.99 / 0.99 / 0.96 / 0.95 |

- **The source is the wall itself.** A cell of the light grid that holds both sides of a thin wall stores the daylight of the outer side and shines with it into the room; the pixels within about a metre see it. The normals in the
  grid do not tell the sides apart (dropping back faces takes light from everywhere alike).
- **What tells the leak apart is its brightness**: it is lit like an outer wall, honest light from a surface nearby in a room is far weaker. So the cure limits only light that comes from nearer than 1-2 m, with
  `L / (1 + L / limit)`: at 0.256 and above nothing changes, at 0.064 the patch starts to fall, at 0.010 it is gone. No dial has to make up for it.
- Longer reach is worse: limit 0.010 up to 3 m room x0.93, up to 5 m x0.90 and the patch stays the same.
- Hall by day x0.91-0.98 (its own drift 0.96-1.05), tavern at night with candles x1.01: unchanged. Bakery of Pritoky 1.4 -> 0.9, room x0.95-0.99. `k031` (log hut, light through many gaps) 5.0 -> 3.1, room x0.85-0.95.
- In the hall and in `k060` the bright areas of the scan (§38) stay: that light comes from farther than 4 m, so it is honest light from windows.
- Price: MoodyLight would need an engine pak again (one file, `Total_Illumination.cfx`, no other Moody mod owns it). Cost in frame time not measured.
- **Judged in 19 scenes with limit 0.010** (07:12-07:45, look 5 before, between and after; picture MoodyBot `reports/night19/corners.jpg`). Tavern corner, patch / wall: 9 h **4.4 -> 1.2**, 13 h grey sky 2.7 -> 1.3, 17 h 2.2 -> 1.2,
  dusk 19.8 h 1.9 -> 1.4. All scenes, median: darkest tenth x0.96, middle x0.96, brightest tenth x0.97.
  - Rooms with a lot of leak light lose more, and look better for it: attic `k053` middle x0.57 (light on a third of the picture was leak), log hut `k048` x0.69 (a beam that glowed), alcove `k115` brightest tenth x0.28
    (it was burnt out white, now the plaster and its drawing can be seen).
  - Unchanged: barn with light through the slits x0.98, street of Miskovice x0.99, lane in Kuttenberg x1.02 (dark parts x0.89), rooms at night with candles x1.04-1.09 (their own drift).
- Open: a look in the game by the user, cost in frame time, other versions of the light setting (the grid is coarser on lower settings), quality cvars untouched.
- **Scan of 41 rooms with the limit on and off** (07:46-08:36, 13 h, four sides each): it takes a visible patch away in **35 rooms** (more than 0.5 % of a view; 25 rooms more than 1 %). Mostly glowing beams and seams under thatched
  roofs, a white alcove (`k115`), a seam along the eaves (`k055`), cloth, plaster beside beams. Median over 164 views: middle x0.95, darkest tenth x0.95; one view in ten loses 20 % or more (attics that were lit by leaks).
  Camera places of twelve of them: MoodyBot `spots/cams.json`, `leak_*`. Compare tour ready: MoodyBot `showcase/corner_tour.toml`.

## 40. MoodyLight 0.3: both shaders built in (2026-12-26 10:47-11:01)
- **User after the compare tour (9 stops, prototype `d5` + sky `e04`): "10/10", new "beats today into the ground, above all the barn is simply wrong with today".** Looking up: no change seen, as wanted.
- One engine pak with two shaders: `Total_Illumination.cfx` (its include `CommonSVO.cfi` patched and written in) and `HDRPostProcess.cfx` (metering, MoodyClouds FINDINGS 53). Limit 0.010 nearer than 1-2 m; sky up to albedo 0.4.
- The leak limit is a dial of the Lua mod now (`leak`, cvar `e_svoTI_Troposphere_Layer1_Rand`, 0 or 1), so `mi_off` and `mi_set leak 0` switch it live. It stays away when the cvar is not 0 at the start (somebody uses the game's
  own atmosphere). The sky part has no switch.
- **The build measures like the prototype**: tavern corner at 9 h, patch / wall 4.3 with `leak` 0, 1.2 with 1 (prototype 4.4 / 1.2); alcove `k115` brightest hundredth 11.8 -> 3.0 nits; sky at 15 / 33 / 55 / 77 degrees
  0.96 / 0.76 / 0.69 / 0.70 (prototype 0.97 / 0.76 / 0.70 / 0.70, without 0.98 / 0.77 / 0.60 / 0.52). A plain start switches all five dials on by itself.
- A trap for tests: MoodyBot's `cvar_scout` sends `mi_off` before it measures, so `mi_status` says "off" there.
- Before a release: cost of both shaders, one zip for pak and mod, player pages.

## 41. The game's own "indoors" is wrong in the open: a yard gets four times darker (2026-12-26 12:25-12:33, user's shots, then measured)
- Church lane in Kuttenberg in the rain, camera at 3070.7 695.0 54.7 and 1.8 m further at 3072.2 696.1 54.8, both under the open sky: ground 7.4 against 1.9 nits, walls 1.6 against 0.5, the sky the same.
- Cause: the engine takes the second place for indoors and applies `e_svoTI_IndoorSkyMultiplier` 0.2 / `e_svoTI_IndoorSunMultiplier` 0.3. **With both at 1 the two places are level** (5.5 and 6.1 nits). The leak limit (`leak` 0 or 1) changes nothing
  there. MoodyLight's dials were off (`mi_off`), so it is the game.
- MoodyLight's own test (25 rays) said "outside" at both places all the time. Built the same day as the dials `sky` and `sun`, **not seen in the game yet, held back for 1.1** (night 20): outside by our test = both multipliers 1, inside = the game's. To look at: arcades, gateways, doorways, the change itself.

## 42. The release zip in the game, frame time, page pictures (night 20, 2026-12-26, 15:54-16:32)
- **The zip runs when it is installed by the README** (all traces of MoodyLight taken out first, zip extracted, the line in `pak.cfg`, the line in `mod_order.txt`): `mi_status` on, room 1.2, window x2, face 0.01, shadow x0.8 (inside), leak 1.
- **No "clear the shader cache" step is needed.** The user cache held only markers of 16 bytes for `total_illumination@*` (12) and `hdrpostprocess@*` (15), written by a start without the pak. With the line back in `pak.cfg` and the cache untouched the next start compiled 7 and 9 of them from
  our pak. Without the pak all of them are markers again.
- `System.LoadTextFile("Shaders/HWScripts/CryFX/Total_Illumination.cfx")` reads the shader source of the pak that wins, our marker `MlLeak` is found in it. Idea for 1.1: `mi_status` can say "the line in pak.cfg is missing" by itself.
- **Frame time** (table in MoodySuite `docs/COST.md`): dark attic +0.03 ms (noise 0.04), empty road +0.23 ms (noise 0.31). Inside nothing, outside very little.
- **Pictures** (13 scenes, `mi_off` against `mi_on`, MoodyLUT off, HDR): clearest are the alcove `k115`, the beam under the thatched roof and the tavern corner; for "dark rooms" the hall in Kuttenberg (`hall2`: ceiling, pillar and table cloth come out). Without MoodyLUT the rooms do not look washed
  out, so the sentence on the page stands. On the page they are brightened (up to x3) with one gain for both halves.
- Trap: the first run lost its pictures. A big file extraction ran next to the start of the game and OBS did not hook (702, MoodyBot FINDINGS 42 again), and stopping it in the middle of a shot left OBS recording. The chain checks the OBS picture after every load now.

## 43. The yard fix measured: rare places, strong effect, no jump at doors (night 20, 2026-12-26, 16:43-18:22)
Build of the day with the two outside dials of section 41 (`sky`, `sun`), storm profile, 13 h, median of the ground / picture in nits with the game's cut against without it.
- **44 places in and around Kuttenberg, Miskovice, Pritoky: 2 of the 18 open ones are hit.** Church lane 3072.2 696.1 (0.34 -> 2.93, **x8.6**) and the gate five metres on, 3077.6 695.1 (0.046 -> 0.354, **x7.3**). The other 16 lie between x0.88 and x1.03 (people, animals and clouds move between the two shots). Under a bright sky the lane differs far less than in a storm.
- **Roofs without walls: 9 of 9 unchanged** (x0.96 to x1.01): arcades, gateways, sheds. No side effect found.
- One narrow gap between houses (3127.6 645.1) gains x1.8 without the cut, but our own test calls it "inside", so the fix does not touch it.
- **19 rooms unchanged where there is light to measure.** Factors above 1.3 only below 0.013 nits (black on every display), that is noise. By our test all closed rooms stay "inside", so the game's cut stays there.
- **Doors: four rooms walked out and in, with the fix and without. No jump that the game does not have**, also not two to four seconds after the door when our test changes sides. Standing, the largest step in half a second is 10 % with the fix and 7 % without (outside, clouds moving), the end values inside are the same
  (0.03 / 0.10 / 2.97 / 1.61 against 0.03 / 0.09 / 2.99 / 1.60 nits). Outside the values drift by a factor of two within a minute because of the clouds, in both settings: compare jumps there, not levels.
- **Where the game goes wrong is not marked in the level file**: the bright and the dark place of the lane lie in the same visibility area, no clip volume within 10 m, no light box that holds only one of them. It is computed by the engine, so it cannot be predicted from the data, only seen.
- State: works, small, held back for 1.1. Open: the user's look in a compare tour.

## 44. The leak limit on the Trosky map and at other hours: good in houses, too dark in closed tents (2026-12-26 21:36-22:48 and 2026-12-28 01:27-01:57, pak 798474e6 = 1.0.0)
Same scan as section 39 (13 h, clear, four sides each, `leak` 1 against 0, the other dials as released), 36 places in 14 villages and castles; pictures at the player's eyes.
- **Houses and attics: as on the Kuttenberg map.** A visible patch goes in **26 of 36 places** (more than 0.5 % of a view; 20 places more than 1 %). Median over 144 views: middle x0.94, darkest tenth x0.91, brightest tenth x0.96 (Kuttenberg x0.95 / x0.95 / x0.97). Strongest under thatched roofs with
  gaps: attic in Tachov (u016) up to 12 % of the view, middle x0.50-0.59; Nebakov mill x0.46-0.79; Semin x0.64-0.71; Zelejov x0.63-0.85. Looked at: glowing beams, straw and cloth get their drawing back, windows and lamps stay.
- **Tents lose honest light.** Nomad camp near Vezicko: patchwork tent (1084.0 1903.5) middle **x0.31 / x0.32 / x0.37 / x0.55** on its four sides (5.6 -> 1.8 nits on the brightest), the cloth goes from grey to nearly black; second one (1082.1 1923.5) x0.60 at worst, dark parts x0.42;
  the closed red tent (1092.9 1928.2) x0.79 and still looks right. On the Kuttenberg map the camp tent at Certovka had x0.69 on one side (dark parts x0.49), overlooked in section 39. Control: see below. Likely reason, not tested: cloth within a metre is lit by the sun and by the ground outside, so it is
  bright and near at the same time, which is what the limit takes for a leak.
- **The inside switch does not help there**: by our own test all three nomad tents are "inside" (13 of 13 rays up, 11-12 of 12 to the sides, label yes). What could tell them apart is the material of the roof (`mat_fabric_items`, section 25). Not built, not measured. Good news for that cure (2026-12-28): Indoor Rain Fix has used the same test since 0.2.0, and at the 218 places of night 15 it takes all 9 tents and none of the 79 rooms for cloth.
- **Control (2026-12-28, 01:29-01:34, game / limit / game / limit / game at 13 h, one side each)**: it is the limit, sure in all three. Middle / darkest / brightest tenth: patchwork tent x0.31 / x0.32 / x0.53, the second one x0.66 / x0.45 / x1.01, the closed red one x0.80 / x0.74 / x0.82; the game's own
  pictures stay within x1.00-x1.04.
- **Open canvas roofs and camps are not touched** (01:34-01:43, eight more places on the Trosky map, four sides each: canvas awnings, lean-tos, wagons, forest camps): middle x0.94-x1.09, median x0.99; only the darkest tenth goes down a little (median x0.93, worst x0.68). People walk through these pictures, so single
  views are soft. So the fault needs a tent that is closed around you: 4 of the 12 cloth places looked at so far (the three of the nomad camp, one side at Certovka).
- **Attics at 7 h, 17 h and 20 h** (game / limit / game / limit / game, the game's own pictures stay within x0.96-x1.04; 2026-12-26 and 2026-12-28, 15 of 15 taken):

| place | 7 h: patch in nits, share of the view | middle | 17 h | middle | 20 h (dusk) | middle |
|---|---|---|---|---|---|---|
| `mines_hut` | 0.83 -> 0.12, 17 % | x0.68 | 1.07 -> 0.15, 15 % | x0.69 | 0.29 -> 0.07, 9 % | x0.77 |
| `k053` | 1.21 -> 0.22, 6 % | x0.85 | 1.17 -> 0.27, 5 % | x0.86 | 0.24 -> 0.09, 1 % | x0.95 |
| `k048` | 0.34 -> 0.10, 3 % | x0.87 | 0.87 -> 0.34, 0.5 % | x0.94 | 0.18 -> 0.08, 0.1 % | x0.95 |
| `k017` | 2.28 -> 0.86, 2 % | x0.98 | 2.67 -> 0.82, 3 % | x1.00 | no patch | x0.92 |
| `k055` | 0.31 -> 0.07, 3 % | x0.94 | 0.52 -> 0.07, 6 % | x0.90 | 0.16 -> 0.06, 0.7 % | x0.97 |

  **The limit works at every hour as it does at noon**: it takes the patches (to a third or less) and leaves the rest of the attic within 15 %, the straw hut of the mines aside. Nothing open here.

## 45. Tents keep their light: the limit rests under cloth (2026-12-30 08:04-08:56, MoodyBot night 22, `experiments/tent_walk.py`, script only, pak 798474e6 unchanged)
The cure for section 44, in 1.0.0. `leak` is 0 when 3 of the 5 roof rays hit cloth (`mat_fabric_items`, `mat_fabric`, `mat_player_only`; ends below 2), and in the open when there is cloth above one of 16 points 3 m and 6 m around the camera. `mi_set leak` and `mi_force` keep their word.
- **Tents: as in the game.** Start / new / start / 1.0.0 without the cure / start / new / start, 13 h, median of the picture against the start pictures:

| tent | new | without the cure |
|---|---|---|
| nomad camp, patchwork (t024) | **x1.00 / x1.00** | x0.31 |
| nomad camp, second one (t026) | **x1.00 / x1.01** | x0.63 |
| nomad camp, closed red one (t010) | **x1.00 / x1.00** | x0.79 |
| bandit camp, map area "vrchlicko" (k015) | **x1.00 / x1.00** | x0.84 |
| tents at Malesov (k090) | **x1.00 / x1.00** | x0.94 |
| bath tent at Certovka (k006), four sides | **x1.00** on all | x0.98 to x1.12 |
| bandit camp near Bohounovice (k037) | **x1.00 / x1.00** | x1.05 |

- **Attics keep the limit**: `k053` x0.84 and `k048` x0.75, the same with and without the cure to the last digit.
- **The roof alone is not enough: a jump at the entrance.** Walking into the patchwork tent at 1.4 m/s, picture against the same walk with the game's value: x0.97 outside, then **x0.50 for about three seconds** (the poll every 2 s and the fade of 3 s), then x1.00. Therefore the points around: with them
  x0.97-1.01 on the whole way in and out, also at a run (4 m/s, from 20 m away), at the red tent and at Certovka as well (single half seconds x0.83-1.17 at the second tent, with the value at 0 the whole time: cloth and leaves move).
- It costs nothing in the open, the limit changes next to nothing there (sections 39, 44), so nobody sees it switch: market of Kuttenberg, past the canvas roof and away: x0.95-1.05, off 6 m before the roof, on again 5 s behind it, one change each way.
- **All 218 places of night 15**: tents 9 of 9 without the limit, **rooms 79 of 79 with it**, none taken for a tent. (In the first run it was 78: `k089`, its door open, 13 of 13 up and 10 of 12 to the sides, cloth in front of the house, was caught by the points around. Since then they do not count under a full roof, 12 of 13 up;
  the four rooms in question and Certovka again with the final script, 09:24-09:26.) In the open the limit rests at 6 of 100 places, under open roofs at 9 of 29.
- Three rooms with an open door read "under" today (`k089`, `k116`, `k135`, 10 of 12 to the sides; "inside" in section 24): only the contact shadow depends on it.
- Cost on the processor: the whole look 0.09 ms, the 16 points 0.04 ms, once every two seconds. No shader work changes.

## 46. 1.1.0 built and put into the game for the user's own play (2026-12-31)
- `notes/yard_light/yard_light_1.1.patch` applied to 1.0.0, script identical to the one of the yard tour (night 22). Against the zip of 1.0.0 only the script, the manifest and the changelog differ, the engine pak is the same (`798474e6`). `test_dial.py`, `test_switch.py`, lint: ok.
- The user judges it while playing, not in the tour. **Not covered by section 43**: the yard fix was measured only around Kuttenberg, at 13 h, mostly in a storm. Open: other towns and castle yards, the Trosky map, dusk and night, and narrow gaps between houses where our own test may change sides while walking (each change fades for 3 s).
- Every change of side is logged with its place (`[MoodyLight] inside at` / `outside at`), so the log of a play session shows where it flips often. `mi_set sky 0.2` = the game's cut, `mi_set sky 1` = 1.1.
- Before a release: frame time, a sentence about yards on the page.

## 47. Together with "Enhanced Global Illumination": it has to load first (2026-12-31, player question; both scripts in LuaJIT against a fake game, not run in the game)
- **The order is the one of `mod_order.txt`**, for the scripts and for `OnGameplayStarted` (kcd.log of today: MoodyWeather, MoodyLUT, IndoorRainFix, MoodyLight both times, as in the file, not by name). Without the file the game loads by name (MoodyLUT FINDINGS section 32), so `enhancedgi` comes before `moodylight` by itself. It has no engine pak: the line in `pak.cfg` plays no part.
- In common: `e_svoTI_PropagationBooster` (our `room`, its profiles 1.3-1.5); in 1.1.0 also `e_svoTI_IndoorSunMultiplier` (our `sun`, its default profile 0.45). `e_svoTI_SSAOAmount` and `e_svoTI_IndoorSkyMultiplier` are in its reset table only.
- **EGI first, save loaded by day: clean.** We find 1.5 (and 0.45), leave them alone, say so in the log; window, face, shadow, leak (and `sky`) work as always. At 21:00 it goes back to the game's values, then `room` is 1 and not our 1.2.
- **MoodyLight first: each spoils the other.** We find the game's 1 and take the dial; EGI writes 1.5 over it, the next save load makes it 1.2 while EGI believes in 1.5. Worse, EGI builds its profile from every value that differs from its table at that moment, so it learns ours: contact shadow 0.8 (loaded in a room), with 1.1.0 `IndoorSkyMultiplier` 1 (loaded outside), and sets them again every morning, wherever the player stands.
- EGI first but the first load at night (21:00-5:10, it rests then): we take `room` (1.1.0 also `sun`), 1.5 from the morning on, 1.2 after the next load by day. Harmless, only not what either wants.
- At its morning switch EGI resets the contact shadow and `sky` to the game's values; ours come back at the next change of side.
- **Cause on our side**: `ours()` compares only the value found first (`base`) with the game's, not the present one. Looking at the present value (neither the game's nor our last one = somebody else's) would make the order matter less; not built.
- Check script: `notes/egi_order/egi_order.py` (local, needs the EGI zip).

## 48. A hut whose light jumps while you stand still: `e_svoTI_AsyncCompute` 1, set by another mod ✅ (2027-01-01, 01:56-02:14, the user's two recordings and three F10 shots; with the switch at 0 it is gone)
Log hut of the charcoal burners' camp near Vrchlicko, camera 2171.93 251.44 54.65, 15 h, no rain, MoodyLight 1.1.0 (pak `798474e6`), our test "inside" the whole time (13/13 up, 12/12 to the sides, label yes), no change of side in the log.
- **What happens**: the picture falls to a fifth and comes back. Playing (88-90 fps): median 0.083 -> 0.017 nits, five times in 24 s, each 0.70-0.75 s long. Paused: 0.090 -> 0.012, with steps between (0.069, 0.039, 0.034). F10: 0.08 / 0.02 / 0.02.
- **What goes away is bounced daylight**: pixels above 5 nits (sun in the door slits) stay, the missing part is bluer than what is left. What is left is as much as the tavern corner keeps without the bounced sun (section 37).
- **Not the cause**:
  - A script, ours or another mod's: timers stand still in the pause menu, the jumps go on. (Our fixed values can still make them stronger or weaker, not tested.)
  - The camera: the idle movement repeats every 8.55 s, the jumps do not come at the same point of it, and in the pause it stands still.
  - The game's indoor cut (section 41): it follows the camera place and fades over 2 s (`e_svoTI_IndoorFadeInTime` 2), the jumps take 0.3 s. The hut lies in no visibility area either.
- **The jumps keep a beat of 0.71-0.72 s**, about 63 frames. The engine renews the stored light block by block and counts its priorities in frames, so one renewal seems to come out without the daylight and the next one repairs it.
- **Cause**: the mod "Enable Async Compute" (`enableasynccompute`, its whole content is `e_svoTI_AsyncCompute=1`, "use asynchronous compute for SVO updates"). Results that differ from one renewal to the next with everything standing still look like two jobs on the graphics card that do not wait for each other.
- **The user sees it far more often with the game in front than in the background.** It fits: in the background the game sleeps 25 ms per frame (`sys_SleepIfInactiveWH`). In the second recording the light settles 2.7 times slower from 17 s on (about 33 fps instead of 88): one jump right at the change, none in the 3.8 s after it, against eight in the 16 s before. Short, so a hint, no proof.
- **Load on the graphics card sets it off** (02:10-02:11, the user's idea: "it flickers when you run commands"). Game paused in the hut, in the background, brightness of the log wall through OBS five times a second, nine blocks of 8 s in mixed order
  (SDR picture under the menu, code values): nothing running 5.97-5.98 (3 of 3 blocks still), six busy processor jobs 5.97-5.98 once the light had settled (3 of 3 still), **six video decoders on the graphics card 4.98-5.73 (3 of 3 blocks)**, about one second after
  they start and back to 5.97 about 3 s after they end. So it needs another job on the card, not the processor. In play the game in front at full speed is probably load enough (not measured).
- The log of the session has ten `WaitForFence(CPU) TIMED OUT` lines; the one of 02:02:16 waited for the second of its three counters, one step behind. ~~A hint at the same thing~~ No: seven such lines came in the next session too (2027-01-01 02:53-04:02), with that mod off and calm light.
- **With `e_svoTI_AsyncCompute` 0 it is gone** (02:13-02:14, typed into the console in the running game, which takes it live and without -devmode; the same nine blocks, same place, paused, in the background): all nine still, 5.97-5.98, the three with the video decoders too. With 1 those three had gone down to 4.98.
- **While playing it stays calm too** (user, 2027-01-01, about 02:55, same hut, the mod switched off in Vortex and the game started again: no line of it in the log any more).
- **Open**: whether MoodyLight makes the jumps stronger at 1 (`mi_off`); what 0 costs in frame time. The switch is back at 1 after a restart as long as that mod is installed.
- **It was on in our measurements too**: the mod is in the lists of the bot runs and in the logs since 2026-12-21 at least. Single odd values in sections 31-45 may come from it; medians over many rooms hardly. Measure light with it at 0 from now on, and without other jobs on the graphics card.

## 49. The flicker at the lower left in a talk: most likely a small table lamp, not the door (2027-01-01, 02:57, the user's recording; read from the picture and the level data, NOT tested in the game)
House next to the hut of section 48 (`house_1s_2r_b1`, our test "inside" at 2182.3 255.9 54.6), talk with a man in armour, camera further back after the choice (2.8-9.4 s of the recording). Mod of section 48 off.
- **What flickers**: the log wall at the lower left with the stool, 0.45 nits with short peaks up to 1.11 (x2.5), eleven peaks in 6.5 s at irregular distances, each 0.1-0.2 s long. The door frame next to it goes along (correlation 0.94) but only by a few percent, the wall on
  the right stands still (0.4 %). Before the choice this part of the room is not in the picture.
- **It is a warm light with a veil in front of the wall**: what comes and goes is redder than the wall (R/G 2.45 against 1.79). Around the stool dark pixels rise x4-5, light ones x1.5, so much of it is added in front; the man, who stands nearer, hardly changes. Light on the wall and in
  the hazy air before it.
- **Source, by the level data**: two table lamps `lampTableRusticSmall` 3 m to either side of the player, 2179.4 255.9 53.9 and 2185.3 256.2 54.1, both with the game's flicker style (`nLightStyle` 20, `fAnimationSpeed` 0.2). Which of the two is not known. After the cut to the woman
  the wall beside her flickers as well (10.8-16.3 nits).
- **The size is the game's usual one**: a torch in a cave had x2.4-3.4 (MoodyBot FINDINGS 45). It shows here because the wall is dark and the light fills a quarter of the picture.
- Not the cause by what they change: ParticlesPlus (through the user's local merge) gives the candle flame other numbers and a little smoke of 1-3 cm, not the light. MoodyLight has no dial on lamps.
- **Left as it is** (user: an odd camera angle). To test if it comes up again: `r_EnableLightStyleAnimationWH` 0 at this place, then back to 1. If the flicker stops, it is the lamp's flicker style. If not: the flame, or the haze itself (the help text of `r_VolumetricFogMinimumLightBulbSize` warns that small lights flicker in the volumetric fog).

## 50. Together with ERVWHDO ("ENHANCED Realistic Visual and Weather HD Overhaul", Nexus 3299): nothing breaks, the order does not matter, the look is untested (2027-01-01, player question; its script 3.0.6 and ours in LuaJIT against a fake game, not run in the game)
- **What was read**: 3.0.6 in full (a local copy). Of the current 3.5.3 only the file list and the changelog on Nexus (custom LUTs, rainbows, save fixes): the same two paks under `Mods\`, no engine pak and no shader. So no file of ours is replaced, and `pak.cfg` plays no part.
- **In common with 1.0.0: two values.**
  - `e_svoTI_PropagationBooster` (our `room`): it writes 1.0 to 1.4 by weather at every load and over 30 s at every change of weather. It loads first: we find its value and leave it alone, or take the dial when its weather stands at 1.0 (1.2 then, again after every load). We load first: it writes over ours.
    In both orders its next change of weather takes the value back. It never learns our values (Enhanced GI does, section 47), so the order does not matter.
  - `e_svoTI_SSAOAmount` (our `shadow`): only with its menu switch for shadow contrast (off by default, 1.545). At the next door we write 0.8 inside and 1 outside over it, so that switch does nothing until the next load.
- **With 1.1.0 a third**: it sets `e_svoTI_IndoorSunMultiplier` to 0.6 when its script starts, before we read it in either order: `sun` is left alone, `sky` works.
- `window`, `face` and `leak` work as always.
- **`leak` and its fog**: it switches `e_svoTI_Troposphere_Active` to 1 on clear days, and the shader source reads our borrowed value (`Layer1_Rand`) in that fog. The two passes of the fog (`computeinjectatmosphere`, `renderatmosphereps`) are markers of 16 bytes in the game's own shader cache, and no pass there is compiled with the
  flag for it (`_RT_SAMPLE2`). Our pak holds the same 23 combinations as the game. So nothing should happen, with our pak or without.
- **Open, and the real question: the picture.** It feeds up to four times as much light into the bounce (`e_svoTI_InjectionMultiplier` 1 to 4, narrower cones). Our limit of 0.010 (section 39) is set for the game's 1: honest light from nearby may reach it now and be cut. Windows x2 come on top, so bright
  rooms may get too bright. It also sets `r_DeferredShading3PL` from 3 to 1, which our `face` sits on.
- It has a switch for `e_svoTI_AsyncCompute` in its menu (off by default): with it on, the jumps of section 48 can come.
- It needs -devmode and a database mod for its menu, and it runs the weather and the colours itself: MoodyWeather and MoodyLUT next to it do the same job twice.
- Check script: `notes/erv_order/erv_order.py` (local, needs its `ervwhdo.lua`). In the game: MoodyBot night 23, block L.

## 51. The face for the player page: x1.5 in a dark room, hardly anything beside a fire (2027-01-01, 06:59-07:15, MoodyBot night 23 block V, 1.1.0, pak 798474e6, `e_svoTI_AsyncCompute` 0)
The reeve beside the small window (house of the sick smith, Miskovice), camera 1541.19 1939.98 145.95, yaw 23, pitch -12.2, 13 h, clear, time at a tenth, MoodyLUT off, 16 s after every switch, the values read back each time. `experiments/light_release.py pairs`, boxes measured with `experiments/face_nits.py`.
- **Fire on the hearth out (five pairs at 13.65 h): cheek 0.27-0.30 -> 0.43-0.45 nits (x1.5), wall 0.13-0.15 -> 0.21 (x1.4-1.6), coat 0.012 -> 0.021 (x1.7).** The same in every pair (in one the head was turned away).
- Fire burning (four pairs, save just loaded): cheek x1.2-1.35, wall x1.2-1.4. The warm light of the fire covers our part, so such a room is no place for a picture.
- **The state of a room's fire depends on the hours that passed in the game**: right after the load it burns at 13 h, after a jump to 9 h and 25 s at 60x it is out and stays out. The lamp on the table burned on all seven days tried (13 h). Look around the room before a picture is taken.
- With MoodyLUT on top, fire burning: cheek 0.114 -> 0.206 (x1.8), wall 0.053 -> 0.085.
- Taken for the page: pair 2, `pages/hdr_src/light_face_off.avif` / `_on.avif` in MoodySuite (same pose, eyes open), view gamma 2.3.

## 52. Where our inside / outside test flips in play, nobody sees it (2027-01-01, 09:33-09:52, MoodyBot night 23 block L, 1.1.0, async compute 0)
The four places of the user's ten logs (203 changes of side) where it changes within seconds: camera at both ends of each, 13 h, clear and in a storm with rain, the state forced out / in / out / in / out (`mi_force`), 8 s each.
- **Middle of the picture "in" against "out": x0.97 to x1.11**, most of them x1.00-1.05; the lit parts x0.96-1.08. Only pixels below 0.05 nits move more (x1.1-1.8). With the fade of 3 s that is not visible. One pair (3220.6 843.5, clear) scatters x0.85-1.11, and so do its own start pictures (people, clouds).
- Strongest: 3209.6 687.0 in the rain, x1.10 (0.40 -> 0.43 nits).
- **No more patience at thresholds needed**, nothing changed in the script. The flips that matter would be those in a yard the game cuts (section 43, 54), and none of the four is one.

## 53. Together with ERVWHDO, its light values written by hand: fits, our part is then mostly the leaks (2027-01-01, 09:00-10:40, same night; answers the open question of section 50)
Its zip 3.5.3 was read (the three Lua files, nothing installed): the same light values as in 3.0.6. Clear day: bounce 1.4, injection 4, cones 4, low-spec mode 2, specular 0.1, indoor sun 0.6, `r_DeferredShading3PL` 1, contact shadow 2.5 / 5, contrast 0.51; storm 1.0 / 1 / 8 for the first three.
`experiments/cvar_scout.py`, 13 h, every step between two start pictures. Median of the picture in nits:

| place | game | game + our mod | ERVWHDO | ERVWHDO + our mod | the same, `leak` 0 |
|---|---|---|---|---|---|
| tavern corner, Miskovice | 0.006 | 0.014 | **0.072** | 0.098 | 0.148 |
| alcove `k115` | 0.016 | 0.033 | **0.085** | 0.079 | 0.097 |
| log hut `k031` | 0.065 | 0.143 | **1.17** | 1.32 | 2.06 |
| hall in Kuttenberg | 0.09 | 0.16 | **0.24** | 0.39 | 0.61 |

- **Its values alone make dark rooms 3 to 18 times as bright as the game does.** So with it there are hardly dark rooms left to help.
- (a) **The limit does cut honest light there**: the hall keeps 64 % of what it has without it (80 % on the game's values, by the same measure). It is a fixed amount, and the bounce is four times as strong. The room is still brighter than with ERVWHDO alone in three of four places, in the alcove x0.98. Leaks are four times as
  strong too and go: the alcove's white wall x0.23.
- (b) Windows x2 do not burn out: brightest hundredth of the hall 12.1 -> 14.4 nits.
- (c) Church lane in its storm, 1.1.0: x5.6 as on the game's values (x9.9), 1.5 m further on, in the open, x0.99. The lane comes up to the street beside it, not above.
- (d) `face` at `r_DeferredShading3PL` 1: the reeve turned and moved in this run, no number for his cheek that can be trusted.
- **Its fog switch makes rooms brighter, with and without us**: `e_svoTI_Troposphere_Active` 1, which it sets on clear days, gives x1.53 in the alcove on the game's own values with `mi_off`. Section 50 expected nothing. **Our borrowed value plays no part in it**: with it at 0 / 0.2 / 1 the fog gives x1.53 / x1.51 / x1.50.
  In the hall the dark parts go down (x0.64-0.77) and the lit ones up (x1.12). **Without our engine pak and our script (both out, game started anew) the alcove gives the same x1.53**, with the value at 1 as well: it is the switch of the game.
- **For a player who asks**: they work together, in any order, nothing to change. If rooms get too bright: `mi_set window 1` and `mi_set room 1`, the leak limit then still earns its place. If they look for more light in halls: `mi_set leak 0`, and the white patches come back.
- Idea, not built: the limit times `e_svoTI_InjectionMultiplier`, so it stays as strict as on the game's values.

## 54. Yards on all maps: the cut in the open is one street in Kuttenberg, 1.1 cures it and harms nothing (2027-01-01, 09:52-11:16, same night)
Closes what section 46 left open. Places found with rays, not by hand (`experiments/yard_find.py`: around every named place of a map a grid of 7 m, kept where at most 2 of 13 rays up and at least 9 of 12 to the sides hit, the closest walls first). `yard_scan.py` as in section 43, storm without rain, 13 h.

| map | places | median | x0.94-1.11 | above |
|---|---|---|---|---|
| Kuttenberg map: villages, castles, camps, mines | 59 | x1.00 | 57 | Danemark x1.94, Opatovice x1.24 |
| Kuttenberg, town centre (63 m around its middle) | 14 | x1.01 | 11 | **3078.6 694.1 x7.8, 3078.6 708.1 x5.6**, 3134.6 582.1 x1.3 |
| Trosky map | 29 | x1.00 | 29 | - |
| Monastery (three parts) | 30 | x1.00 | 30 | - |

- **The two real ones are the church lane and its gate of sections 41 and 43 again** (3072-3079 / 694-708, some 15 m of street). Danemark is a camera in the water, the one at x1.3 has a soldier walking into the second picture (seen in the pictures). Opatovice (1881 2963) is small and not looked into.
- **Nowhere darker, no room among them**: our test says "outside" at all 132.
- The lane at other hours, same storm: **dusk (20.3 h) x3.9-5.8**, at 0.01 -> 0.06 nits; midnight: black with and without (below 0.002 nits).
- So the fix of 1.1.0 is worth one busy street by day and at dusk. On the page "a few yards and lanes" is right, "many" would not be.

## 55. Together with Enhanced Global Illumination in the real game: as read from the scripts (2027-01-01, 11:25-11:32, same night; its zip 1.3.3, a fresh start and a load each, out again afterwards)
Confirms section 47. Values read back by day (13 h, its profile "balanced": bounce 1.5, injection 3, indoor sun 0.45, cones 4, specular 0.5):

| | EGI first in `mod_order.txt` | MoodyLight first |
|---|---|---|
| after the load | bounce 1.5, sun 0.45, both "another mod sets it, left alone" in the log | bounce 1.5, sun 0.45 |
| in a room | shadow 0.8, sky 0.2, leak 1, window x2, face 0.01: all ours work, EGI's stay | the same, but sun 0.3 instead of 0.45 |
| in the church lane | sky 1, sun 0.45 | sky 1, sun 1 |

- In the right order nothing is lost on either side. In the wrong one only the indoor sun is ours instead of its own after the first load (bounce follows at the next one, section 47). The pictures agree within 4 % in the hall and 7 % in the lane (0.34 / 0.33 and 21.4 / 22.8 nits).
- No error in the log in either order. **The advice stays: EGI above MoodyLight in the load order.** The cure in our script (look at the present value, not at the first one) would buy little: not worth a change on its own.

## 56. 1.1.0 before its release: ready, apart from the user's own impression (2027-01-01, MoodyBot night 23 block L)
- Flips at thresholds: invisible (52). Yards on all maps: 132 places, cured where the game cuts, darker nowhere (54). With Enhanced GI and ERVWHDO: fits (53, 55).
- **Frame time**: attic 0.00 ms (noise 0.04), empty road +0.12 ms (noise 0.09); the numbers of the page (1.0.0: 0.03 / 0.23) still hold. Table in MoodySuite `docs/COST.md`.
- **The user played with it from 2026-12-31 15:34 to 2027-01-01 04:02, about nine hours: nothing odd noticed.** 220 changes of side in the logs, no error. Page: the question about yards that get darker is out, the lane and the two new dials are in.
