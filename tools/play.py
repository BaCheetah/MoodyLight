"""Play build for the user (dev, never released): the Lua mod and the engine pak.

  python -I tools/play.py build | install | remove [--game <KCD2 folder>]     (install / remove: game closed)
  build    the Lua mod only (dist/moodylight); the pak: tools/build.py
  install  the Lua mod, dist/package/Engine/MoodyLight.pak and its line in pak.cfg
  remove   both out: the mod goes, the line in pak.cfg is switched off (the pak file stays)
Way back to 0.2 (dials only): mi_set leak 0 for the corners, moody pak disable light for both shaders. 0.1: git, cb3c39e.
Key in game: tools/light.ahk, F7 = MoodyLight on / off (file moodylight_in.lua in the game folder).
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'moodykit'))
import luamod  # noqa: E402
import pakcfg  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as pak  # noqa: E402

MOD, TABLE, TEXT = 'moodylight', 'MoodyLight', 'Dev build: more light in dark rooms, no daylight through walls, a calmer eye under the sky.'
MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<kcd_mod>
  <info>
    <name>MoodyLight</name>
    <modid>moodylight</modid>
    <description>%s</description>
    <author>BaCheetah</author>
    <version>%s</version>
  </info>
</kcd_mod>
"""
# key from outside the game: tools/light.ahk writes <game>/moodylight_in.lua = return "<id>", read once a second (dev only)
KEYS = """
do
	local M = %(table)s
	function M.Toggle()
		if M.on then M.Off() else M.On() end
		if MoodyLUT and MoodyLUT.say then pcall(MoodyLUT.say, M.on and "MoodyLight on" or "MoodyLight off", 2) end
	end
	local function inbox() local ok, id = pcall(dofile, "moodylight_in.lua"); return ok and id or nil end
	function M.Keys(gen)
		if gen ~= M.keyGen then return end
		local id = inbox()
		if id and id ~= M.lastId then M.lastId = id; pcall(M.Toggle) end
		Script.SetTimer(1000, function() M.Keys(gen) end)
	end
	local started = M.OnGameplayStarted
	function M:OnGameplayStarted()
		-- never kill an id from before the load: ids start again at 1, it would hit another mod's new timer (FINDINGS 27)
		M.keyGen = (M.keyGen or 0) + 1
		local gen = M.keyGen
		Script.SetTimer(1000, function() M.Keys(gen) end)
		started(M)
	end
	M.lastId = inbox()
end
"""
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('verb', choices=['build', 'install', 'remove'])
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'))
    a = ap.parse_args()
    if not a.game and a.verb != 'build':
        sys.exit('--game or KCD2_GAME required')
    if a.verb == 'remove':
        luamod.uninstall(MOD, a.game)
        return print(pakcfg.select(a.game, [pak.GRID.pak_name], None))
    src, dist = (os.path.join(ROOT, 'dist', d) for d in ('play_src', MOD))
    os.makedirs(src, exist_ok=True)
    with open(os.path.join(ROOT, 'src', 'lua', MOD + '.lua'), encoding='utf-8') as f:
        lua = f.read()
    with open(os.path.join(src, MOD + '.lua'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(lua + KEYS % dict(table=TABLE))
    with open(os.path.join(src, 'mod.manifest'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(MANIFEST % (TEXT, pak.GRID.version))
    luamod.build(src, MOD, dist)
    if a.verb == 'install':
        built = os.path.join(pak.GRID.pkg, 'Engine', pak.GRID.pak_name)
        if not os.path.exists(built):
            sys.exit('no engine pak yet: python -I tools/build.py')
        luamod.install(MOD, dist, a.game)
        pak.install(built, a.game)
        print(pakcfg.select(a.game, [pak.GRID.pak_name], pak.GRID.pak_name))


if __name__ == '__main__':
    main()
