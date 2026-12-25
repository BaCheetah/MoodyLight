"""Play build for the user (dev, never released): MoodyLight as a mod of its own.

  python -I tools/play.py build | install | remove [--old] [--game <KCD2 folder>]     (install / remove: game closed)
  0.2 (default): src/lua/moodylight.lua, engine dials only. The engine pak must be OUT of pak.cfg (moody pak disable light): without the
      old switch its shader is on everywhere.
  --old = 0.1: src/dev/moodylight_inside.lua, needs the engine pak (moody pak enable light).
Key in game: tools/light.ahk, F7 = MoodyLight on / off (file moodylight_in.lua in the game folder).
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'moodykit'))
import luamod  # noqa: E402

MOD = 'moodylight'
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
VERSIONS = {
    False: dict(file=('src', 'lua', 'moodylight.lua'), table='MoodyLight', version='0.2.0', text='Dev build: more light in dark rooms, engine dials only.'),
    True: dict(file=('src', 'dev', 'moodylight_inside.lua'), table='MoodyInside', version='0.1.0', text='Dev spike: softer corners and more bounce light inside buildings.'),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('verb', choices=['build', 'install', 'remove'])
    ap.add_argument('--old', action='store_true', help='version 0.1 with the engine pak')
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'))
    a = ap.parse_args()
    v = VERSIONS[a.old]
    if not a.game and a.verb != 'build':
        sys.exit('--game or KCD2_GAME required')
    if a.verb == 'remove':
        return luamod.uninstall(MOD, a.game)
    src, dist = (os.path.join(ROOT, 'dist', d) for d in ('play_src', MOD))
    os.makedirs(src, exist_ok=True)
    with open(os.path.join(ROOT, *v['file']), encoding='utf-8') as f:
        lua = f.read()
    with open(os.path.join(src, MOD + '.lua'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(lua + KEYS % v)
    with open(os.path.join(src, 'mod.manifest'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(MANIFEST % (v['text'], v['version']))
    luamod.build(src, MOD, dist)
    if a.verb == 'install':
        luamod.install(MOD, dist, a.game)
        print('engine pak: moody pak %s light' % ('enable' if a.old else 'disable'))


if __name__ == '__main__':
    main()
