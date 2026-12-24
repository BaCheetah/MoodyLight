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
