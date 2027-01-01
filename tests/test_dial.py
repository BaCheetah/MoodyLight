"""The dials of MoodyLight without the game:  python tests/test_dial.py      (needs lupa; the inside switch: test_switch.py)"""
import os

import lupa.luajit21 as lupa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB = r'''
LOG, CMD, SETS, TIMERS, RELOADS = {}, {}, 0, {}, 0
CV = { e_svoTI_PropagationBooster = %s, wh_e_ReflexLightDiffuseMultiplier = %s, r_3PLAverageIlluminanceAttenuationMin = %s, e_svoTI_SSAOAmount = %s, e_svoTI_Troposphere_Layer1_Rand = %s, e_svoTI_IndoorSkyMultiplier = 0.2,
  e_svoTI_IndoorSunMultiplier = 0.3 }
local function light(x) return { bActive = true, GetWorldPos = function() return { x = x, y = 0, z = 0 } end, OnPropertyChange = function() RELOADS = RELOADS + 1 end } end
LIGHTS = { light(5), light(40), light(500) }
System = { LogAlways = function(s) LOG[#LOG + 1] = s end, AddCCommand = function(n, c) CMD[n] = c end, GetCVar = function(n) return CV[n] end,
  SetCVar = function(n, v) SETS = SETS + 1 CV[n] = v end, GetEntitiesByClass = function() return LIGHTS end, GetViewCameraPos = function() N = 0 return { x = 1, y = 2, z = 3 } end }
Script = { SetTimer = function(ms, f) TIMERS[#TIMERS + 1] = f return #TIMERS end, KillTimer = function() error("no KillTimer") end }
UIAction = { RegisterEventSystemListener = function(t, s, e, f) LISTENER = function() t[f](t) end end }
function gameplay(inside, stuff)
  INSIDE, STUFF = inside, stuff
  player = { id = 1, GetPos = function() return { x = 1, y = 2, z = 1 } end, GetWorldPos = function() return { x = 1, y = 2, z = 1 } end }
  LISTENER()
end
ent_static, g_HitTable = 1, {}
System.GetSurfaceTypeNameById = function(i) return i end
System.LoadTextFile = function() return TEXT end
XGenAIModule = { IsPointInAreaWithLabel = function() return false end }
Physics = { RayWorldIntersection = function(_, _, _, _, _, _, hits) hits[1] = { surface = STUFF or "mat_wood" } return INSIDE and 1 or 0 end }
function run(c, line) loadstring((CMD[c]:gsub("%%%%line", '"' .. (line or "") .. '"')))() end
'''
bad = 0
logs = []


def check(name, ok, more=''):
    global bad
    bad += not ok
    print('%-4s %s %s' % ('ok' if ok else 'BAD', name, '' if ok else more))


def new(room='1', window='0.56', face='0.0015', shadow='1', leak='0'):
    L = lupa.LuaRuntime(unpack_returned_tuples=True)
    L.execute(STUB % (room, window, face, shadow, leak))
    with open(os.path.join(ROOT, 'src', 'lua', 'moodylight.lua'), encoding='utf-8') as f:
        L.execute(f.read())
    G = L.globals()
    return G, lambda: tuple(None if x is None else round(x, 5) for x in (
        G.CV.e_svoTI_PropagationBooster, G.CV.wh_e_ReflexLightDiffuseMultiplier, G.CV.r_3PLAverageIlluminanceAttenuationMin, G.CV.e_svoTI_SSAOAmount,
        G.CV.e_svoTI_Troposphere_Layer1_Rand))


def said(G, text):
    return sum(text in s for s in G.LOG.values())


yard = lambda: (round(G.CV.e_svoTI_IndoorSkyMultiplier, 5), round(G.CV.e_svoTI_IndoorSunMultiplier, 5))      # the game's cut for rooms
GAME, IN, OUT = (1, 0.56, 0.0015, 1, 0), (1.2, 1.12, 0.01, 0.8, 1), (1.2, 1.12, 0.01, 1, 1)
G, v = new()
check('main menu: only the window dial, before the level loads', v() == (1, 1.12, 0.0015, 1, 0), v())
G.gameplay(True)
check('gameplay in a room: all five', v() == IN, v())
check('  the cut for rooms is the game\'s', yard() == (0.2, 0.3), yard())
check('  no window light had to be loaded again', G.RELOADS == 0, G.RELOADS)
n = G.SETS
G.gameplay(True)
check('a second load writes nothing twice', v() == IN and G.SETS == n and G.MoodyLight.dial.room.base == 1, G.SETS - n)
G.CV.e_svoTI_PropagationBooster = 1
G.gameplay(False)
check('a load that reset a cvar: written again; outside the full contact shadow', v() == OUT, v())
check('  and no cut for rooms in the open', yard() == (1, 1), yard())
G.run('mi_off')
check('  off outside: the game\'s cut is back', yard() == (0.2, 0.3) and v() == GAME, (yard(), v()))
G.run('mi_on')
check('  on again', yard() == (1, 1), yard())
G.run('mi_set', 'sky 0.5')
check('  mi_set sky', yard() == (0.5, 1), yard())
G.run('mi_set', 'sky 1')
G.gameplay(True)
G.run('mi_off')
check('off: the game', v() == GAME, v())
check('  the two window lights near by were loaded again', G.RELOADS == 6, G.RELOADS)
G.gameplay(True)
check('off survives a load', v() == GAME, v())
G.run('mi_on')
check('on again', v() == IN and G.RELOADS == 8, (v(), G.RELOADS))
G.run('mi_set', 'room 1.35')
G.run('mi_set', 'face 0.02')
G.run('mi_set', 'shadow 0.7')
check('mi_set', v() == (1.35, 1.12, 0.02, 0.7, 1), v())
G.run('mi_set', 'leak 0')
check('in a room mi_set leaves the cut alone', yard() == (0.2, 0.3), yard())
check('the leak switch alone', v() == (1.35, 1.12, 0.02, 0.7, 0), v())
G.run('mi_set', 'leak 1')
G.run('mi_set', 'window 1')
check('window x1 = as the game', v()[1] == 0.56 and G.RELOADS == 10, v())
G.run('mi_set', 'room 9')
G.run('mi_set', 'shadow 0')
check('limits hold', v()[0] == 2 and v()[3] == 0.3, v())
for line in ('abc', '1.4', 'room', 'room x', ''):
    before = v()
    G.run('mi_set', line)
    check('nonsense changes nothing: %r' % line, v() == before)
check('usage names every dial', all(said(G, 'usage: mi_set %s' % d) for d in ('room', 'window', 'face', 'shadow', 'leak', 'sky', 'sun')))
G.run('mi_status')
check('a game that does not give the shader file: no word about the pak', not said(G, 'HALF ON'))
check('the lines light.ahk reads', said(G, '[MoodyLight] status: on, force auto') > 0 and said(G, '[MoodyLight] inside at ') > 0)
logs += list(G.LOG.values())
G, v = new()
TENT = IN[:4] + (0,)
G.gameplay(True, 'mat_fabric_items')
check('a tent: the cut for rooms stays the game\'s', yard() == (0.2, 0.3), yard())
check('a tent: the leak limit rests, the rest as in a room', v() == TENT, v())
check('  the line light.ahk reads, and it says tent', said(G, '[MoodyLight] inside at ') == 1 and said(G, 'tent,') == 1)
G.run('mi_status')
check('  mi_status says it too', said(G, 'leak 1 not in tents: now 0') == 1 and said(G, 'inside, tent: up 13/13') == 1)
G.run('mi_set', 'leak 1')
check('  mi_set leak keeps its word in a tent', v() == IN, v())
G.run('mi_set', 'leak 0.5')
check('  also with half of it', v() == IN[:4] + (0.5,), v())
G.run('mi_off')
check('  off: the game', v() == GAME, v())
logs += list(G.LOG.values())
G, v = new()
G.gameplay(True, 'mat_fabric_items')
G.run('mi_force', 'in')
G.MoodyLight.Check(True)
check('mi_force in: a room, whatever the roof is made of', v() == IN, v())
G.run('mi_force', 'auto')
G.MoodyLight.Check(True)
check('  auto: a tent again', v() == TENT, v())
G.gameplay(True)
check('a load from a tent into a room', v() == IN, v())
G.gameplay(True, 'mat_fabric_items')
check('  and back', v() == TENT, v())
G.run('mi_off')
G.run('mi_on')
check('  off and on in a tent', v() == TENT, v())
logs += list(G.LOG.values())
G, v = new(room='1.5')
G.gameplay(True)
G.gameplay(True)
check('another mod uses the room dial: left alone, said once, the others work', v() == (1.5, 1.12, 0.01, 0.8, 1) and said(G, 'another mod') == 1, v())
G.run('mi_set', 'room 1.3')
check('  mi_set takes it over', v()[0] == 1.3)
G.run('mi_off')
check('  off gives the other value back', v() == (1.5, 0.56, 0.0015, 1, 0), v())
logs += list(G.LOG.values())
G, v = new(leak='2')
G.gameplay(True)
check('somebody uses the game\'s atmosphere: the leak dial stays away', v() == IN[:4] + (2,), v())
logs += list(G.LOG.values())
G, v = new('nil', 'nil', 'nil', 'nil', 'nil')
G.gameplay(True)
G.run('mi_status')
G.run('mi_off')
check('a game without the dials: no error, nothing written', G.SETS == 0, G.SETS)
logs += list(G.LOG.values())
for text, words in (('float x;', 1), ('float MlLeak(float x);', 0)):
    G, v = new()
    G.TEXT = text
    G.gameplay(True)
    G.run('mi_status')
    check('mi_status %s the missing pak' % ('names' if words else 'does not talk about'), said(G, 'HALF ON') == words and said(G, 'pak.cfg needs') == words)
    logs += list(G.LOG.values())
check('no log line over 80 characters', max(len(s) for s in logs) <= 80, max(logs, key=len))
print('RESULT', 'ok' if not bad else '%d BAD' % bad)
raise SystemExit(bool(bad))
