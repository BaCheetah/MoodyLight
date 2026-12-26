# MoodyLight

Light for *Kingdom Come: Deliverance II*: dark corners stay dark, but you can read them. Daylight no longer leaks through walls into rooms, and
looking up into a cloudy sky no longer turns the picture down as much.

**Not released yet.** This repository holds the work in progress; there is no download. Part of the Moody suite
(MoodyRain, MoodyClouds, MoodyWeather, MoodyLUT).

## How it works
- **A Lua mod** sets four light values of the game (reach of bounced light, daylight at windows, light on faces, contact shadow inside rooms) and
  switches the first shader on. `mi_off` puts everything it set back.
- **An engine pak** patches two shaders. `Total_Illumination.cfx`: cells of the light grid that hold both sides of a thin wall shine into the
  room with the daylight of the outer side; light from nearer than two metres is limited to what honest light there can reach.
  `HDRPostProcess.cfx`: the meter of the automatic exposure takes the sky for a dark surface, so a picture full of sky was turned down; the more
  sky, the brighter the surface it now counts as. This one is always on while the pak is installed.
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
