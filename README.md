# MoodyLight

Interior light for *Kingdom Come: Deliverance II*: dark corners stay dark, but you can read them. The lit parts of a
room, window light and lamp pools, stay as the game has them. Outdoors nothing changes.

**Not released yet.** This repository holds the work in progress; there is no download. Part of the Moody suite
(MoodyRain, MoodyClouds, MoodyWeather, MoodyLUT).

## How it works
- An engine pak patches one shader, `DeferredShading.cfx`, and in it only the ambient occlusion pass (SSDO): the corner
  shadow never swallows all the light that reaches a corner.
- A small Lua switch turns it on only inside buildings (the game's own area label `interior`) and fades it in and out
  over about three seconds.
- Measured facts, with dates and numbers: [docs/FINDINGS.md](docs/FINDINGS.md).

## Build (developers)
The repository holds no game files: the shader change is a patch (positions, the SHA-256 of the vanilla file and our
own lines). Your own game provides the vanilla shader at build time.

```
python -I tools/build.py --game "<KCD2 folder>" --modtools "<KCD2 Mod Tools folder>"
```

Needs Python 3.11+ and the KCD2 Mod Tools (ShaderCacheGen). Build with the game closed. The output is
`dist/package/Engine/MoodyLight.pak`; it goes into `<KCD2>/Engine/` with a line `engine\MoodyLight.pak` in
`Data/pak.cfg` after `engine\shadersbin.pak`.
