"""Play build of the spike for the user (dev, never released): the switch src/dev/moodylight_inside.lua as a mod of its own.

  python -I tools/play.py install | remove [--game <KCD2 folder>]     (game closed; the shader pak is installed separately)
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
    <description>Dev spike: softer corners and more bounce light inside buildings.</description>
    <author>BaCheetah</author>
    <version>0.1.0</version>
  </info>
</kcd_mod>
"""
TOGGLE = """
function MoodyInside.Toggle()
	if MoodyInside.on then MoodyInside.Off() else MoodyInside.On() end
	local text = MoodyInside.on and "MoodyLight on" or "MoodyLight off"
	if MoodyLUT and MoodyLUT.say then pcall(MoodyLUT.say, text, 2) end
end

-- "off" has to show the game's picture: with its start value 2000 the dev pak falls back to ML_MODE (new shadow on)
do
	local restore = MoodyInside.Restore
	function MoodyInside.Restore()
		restore()
		if MoodyInside.base then pcall(System.SetCVar, "r_ssdoFadeoutBegin", 2001) end
	end
end

-- key from outside the game: tools/light.ahk writes <game>/moodylight_in.lua = return "<id>", read once a second
do
	local M = MoodyInside
	local function inbox() local ok, id = pcall(dofile, "moodylight_in.lua"); return ok and id or nil end
	function M.Keys()
		local id = inbox()
		if id and id ~= M.lastId then M.lastId = id; pcall(M.Toggle) end
		M.keyTimer = Script.SetTimer(1000, M.Keys)
	end
	local started = M.OnGameplayStarted
	function M:OnGameplayStarted()
		-- never kill an id from before the load: ids start again at 1, it would hit another mod's new timer (FINDINGS 27)
		M.keyTimer = Script.SetTimer(1000, M.Keys)
		started(M)
	end
	M.lastId = inbox()
end
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('verb', choices=['install', 'remove'])
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'))
    a = ap.parse_args()
    if not a.game:
        sys.exit('--game or KCD2_GAME required')
    if a.verb == 'remove':
        return luamod.uninstall(MOD, a.game)
    src, dist = (os.path.join(ROOT, 'dist', d) for d in ('play_src', MOD))
    os.makedirs(src, exist_ok=True)
    with open(os.path.join(ROOT, 'src', 'dev', 'moodylight_inside.lua'), encoding='utf-8') as f:
        lua = f.read()
    with open(os.path.join(src, MOD + '.lua'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(lua + TOGGLE)
    with open(os.path.join(src, 'mod.manifest'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(MANIFEST)
    luamod.build(src, MOD, dist)
    luamod.install(MOD, dist, a.game)


if __name__ == '__main__':
    main()
