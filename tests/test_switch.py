"""The inside switch without the game:  python tests/test_switch.py [old]     (needs lupa; old = src/dev/moodylight_inside.lua, 0.1)

1. the rule on tests/places.json: 217 places on three maps, each [id, truth, roof rays of 5, up rays of 13, side rays of 12, label], truth
   judged on pictures only (docs/FINDINGS.md section 24);  2. walks seen in play (section 28);  3. tents;  4. timers: a load, a pause, a stolen timer."""
import json
import os
import sys

import lupa.luajit21 as lupa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = 'old' in sys.argv[1:]
FILE = ('dev', 'moodylight_inside.lua') if OLD else ('lua', 'moodylight.lua')
STUB = r'''
LOG, TIMERS, CV, NOW, ID, LISTENER = {}, {}, { r_ssdoFadeoutBegin = 2000, r_ssdoFadeoutEnd = 4000, e_svoTI_DiffuseAmplifier = 1,
  e_svoTI_PropagationBooster = 1, wh_e_ReflexLightDiffuseMultiplier = 0.56, r_3PLAverageIlluminanceAttenuationMin = 0.0015, e_svoTI_SSAOAmount = 1,
  e_svoTI_Troposphere_Layer1_Rand = 0 }, 0, 0, nil
KILLS = 0
System = { LogAlways = function(s) LOG[#LOG + 1] = s end, AddCCommand = function() end, GetCVar = function(n) return CV[n] end,
  SetCVar = function(n, v) CV[n] = v end, GetSurfaceTypeNameById = function(i) return i end, GetViewCameraPos = function() N = 0 return { x = 1, y = 2, z = 3 } end }
Script = { SetTimer = function(ms, f) ID = ID + 1 TIMERS[ID] = { at = NOW + ms, f = f } return ID end,
  KillTimer = function(i) KILLS = KILLS + 1 TIMERS[i] = nil end }
UIAction = { RegisterEventSystemListener = function(t, s, e, f) LISTENER = function() t[f](t) end end }
CLOCK = 0
os = { clock = function() return CLOCK end }
player = { id = 1, GetPos = function() return { x = 1, y = 2, z = 1.35 } end }
ent_static, g_HitTable = 1, {}
UPS, SIDES, LABEL, CLOTH, AROUND = 0, 0, false, 0, 0       -- so many of the 5 roof rays hit cloth; so many of the points around are under cloth
XGenAIModule = { IsPointInAreaWithLabel = function() return LABEL end }
-- the order in the mod: 5 roof rays, 13 up, 12 to the sides; in the open 16 points around
Physics = { RayWorldIntersection = function(_, _, _, _, _, _, hits) N = N + 1
  if hits then hits[1] = { surface = (N <= CLOTH or N > 30) and "mat_fabric_items" or "mat_wood" } end
  if N > 30 then return N - 30 > 16 - AROUND and 1 or 0 end
  if N <= 5 then return N <= UPS and 1 or 0 end
  if N <= 18 then return N - 5 <= UPS and 1 or 0 end
  return N - 18 <= SIDES and 1 or 0 end }
function run(ms)      -- time in steps of 50 ms, timers and the clock together
  for _ = 1, ms / 50 do NOW, CLOCK = NOW + 50, CLOCK + 0.05
    local due = {} for i, t in pairs(TIMERS) do if t.at <= NOW then due[#due + 1] = i end end table.sort(due)
    for _, i in ipairs(due) do local t = TIMERS[i] if t then TIMERS[i] = nil t.f() end end
  end end
function polls() local n = 0 local old = MoodyInside.Check MoodyInside.Check = function(...) n = n + 1 return old(...) end run(20000) MoodyInside.Check = old return n end
function load() TIMERS, ID = {}, 0 LISTENER() end
'''
bad = 0


def check(name, ok, more=''):
    global bad
    bad += not ok
    print('%-4s %s %s' % ('ok' if ok else 'BAD', name, more))


def new():
    L = lupa.LuaRuntime(unpack_returned_tuples=True)
    L.execute(STUB)
    with open(os.path.join(ROOT, 'src', *FILE), encoding='utf-8') as f:
        L.execute(f.read())
    L.execute('MoodyInside = MoodyInside or MoodyLight')
    return L, L.globals()


def full():
    """the effect that only rooms get is fully on"""
    return G.CV.r_ssdoFadeoutBegin == 2005 if OLD else abs(G.CV.e_svoTI_SSAOAmount - 0.8) < 1e-6


def game():
    return G.CV.r_ssdoFadeoutBegin == 2001 and G.CV.e_svoTI_DiffuseAmplifier == 1 if OLD else G.CV.e_svoTI_SSAOAmount == 1


L, G = new()
judge = L.eval('function(roof, up, side, label, was) return MoodyInside.Judge({ roof = roof, up = up, side = side, label = label }, was) end')

# 1. the judged places
P = json.load(open(os.path.join(ROOT, 'tests', 'places.json'), encoding='utf-8'))
for was in (None, 'inside'):
    n = {t: [0, 0] for t in ('in', 'out', 'under', 'tent')}
    miss = []
    for i, t, roof, up, side, label in P:
        r = judge(roof, up, side, bool(label), was) == 'inside'
        n[t][0] += r
        n[t][1] += 1
        if t in ('in', 'out') and r != (t == 'in'):
            miss.append(i)
    print('     was %-7s' % was, '  '.join('%s %d/%d' % (t, *v) for t, v in n.items()))
    if was is None:
        check('rooms inside, open air not', n['in'][0] == n['in'][1] and not n['out'][0], miss)
    else:
        check('stepping out of a room: at most the ruin t004 holds on', set(miss) <= {'t004'}, miss)

# 2. walks in play, 2026-12-23: (roof, up, side, label)
def walk(steps):
    was, seen = None, []
    for s in steps:
        was = judge(*s, was)
        seen.append(was)
    return seen


check('bathhouse gallery and stairs', set(walk([(5, 13, 12, True), (3, 8, 12, True), (3, 9, 12, True), (2, 6, 12, True), (5, 13, 12, True)])) == {'inside'})
check('bathhouse entered through the gallery', walk([(3, 8, 12, True)]) == ['inside'])
check('fortress hall does not flicker', set(walk([(5, 13, 11, False), (5, 13, 9, False), (5, 13, 11, False), (5, 13, 9, False)])) == {'inside'})
check('fortress: from the hall to the yard', walk([(5, 13, 11, False), (5, 13, 9, False), (2, 7, 10, False)])[-1] == 'outside')
check('eaves right after a house', walk([(5, 13, 12, False), (5, 10, 10, False)])[-1] == 'under')
check('eaves, never inside before', walk([(5, 13, 9, False)]) == ['under'])
check('street in front of the bathhouse', walk([(5, 13, 12, True), (2, 6, 12, False)])[-1] == 'outside')

# 3. tents (section 45): cloth roof = the leak limit rests; the state must not flicker at the edge of an awning
if not OLD:
    leak = lambda: round(G.CV.e_svoTI_Troposphere_Layer1_Rand, 3)
    put = lambda up, side, cloth: (setattr(G, 'UPS', up), setattr(G, 'SIDES', side), setattr(G, 'CLOTH', cloth))
    said = lambda t: sum(t in s for s in G.LOG.values())
    put(0, 3, 0)
    G.load()
    check('open air: limit on', leak() == 1)
    put(13, 12, 5)
    G.run(3000)
    check('  into a tent: it fades', 0 < leak() < 1, leak())
    G.run(3000)
    check('  and is off', leak() == 0 and full())
    put(0, 3, 0)
    G.run(6000)
    check('  out again: on', leak() == 1 and game())
    n = said('at 1.0')
    put(5, 3, 3)
    G.run(6000)
    check('awning: no room, but cloth', leak() == 0 and game() and said('at 1.0') == n + 1)
    for c in (2, 3, 2, 4, 2, 3):
        put(5, 3, c)
        G.run(2000)
    check('  its edge does not flicker', leak() == 0 and said('at 1.0') == n + 1)
    put(5, 3, 1)
    G.run(6000)
    check('  the wooden roof beside it ends it', leak() == 1 and said('at 1.0') == n + 2)
    put(13, 12, 2)
    G.run(6000)
    check('a room with a cloth hung under the ceiling stays a room', leak() == 1 and full())
    G.AROUND = 16
    G.run(6000)
    check('  tents outside do not matter in a room', leak() == 1)
    put(13, 10, 0)
    G.run(6000)
    check('  also not with its door open', leak() == 1)
    G.AROUND = 0
    put(0, 3, 0)
    G.run(6000)
    n = said('at 1.0')
    G.AROUND = 1
    G.run(6000)
    check('a tent some metres away: off before we are in it, no log line', leak() == 0 and game() and said('at 1.0') == n)
    M = G.MoodyLight
    M.Why()
    check('  mi_why says it', said('outside, tent near by: up 0/13') == 1)
    G.AROUND = 0
    G.run(4000)
    G.AROUND = 1
    G.run(4000)
    check('  a gap of two polls between two tents: still off', leak() == 0)
    G.AROUND = 0
    G.run(12000)
    check('  walked away: on', leak() == 1)
    put(13, 12, 0)

# 4. timers
G.UPS, G.SIDES = 13, 12
G.load()
M = G.MoodyInside
check('load inside: at full effect at once', M.w == 1 and full())
check('one poll every 2 s after a load', G.polls() == 10)
G.UPS, G.SIDES = 0, 0
G.run(1000 + 2000)
check('fade runs', 0 < M.w < 1, 'w %.2f' % M.w)
G.run(4000)
check('fade ends outside', M.w == 0 and game())
lost = lambda: sum('timer lost' in s for s in G.LOG.values())
G.load()
G.run(3000)
G.CLOCK += 120                    # paused: the clock goes on, the timers stand still
G.run(40000)
check('pause right after a load: no false alarm', lost() == 0)
check('  and still one poll', G.polls() == 10)
G.load()
G.run(20000)
G.CLOCK += 120                    # the other kind of pause: all timers are overdue at once, the 35 s check comes first
G.NOW += 120000
G.run(10000)
check('pause with overdue timers: no false alarm', lost() == 0)
check('  and still one poll', G.polls() == 10)
G.load()
G.TIMERS[1] = None                # another mod kills "its" old id 1 = our new poll
G.run(12000)
check('stolen poll timer: found and started again', lost() == 1)
check('  and one poll only', G.polls() == 10)
G.run(30000)
G.UPS, G.SIDES = 13, 12
G.run(2500)
for i, t in list(G.TIMERS.items()):
    if t.at - G.NOW <= 250:
        G.TIMERS[i] = None        # the running fade loses its timer
G.run(9000)
check('a fade without its timer ends anyway', M.w == 1, 'w %.2f' % M.w)
M.Off()
n = G.polls()
check('off: no polls, values of the game', n == 0 and game())
M.On()
M.On()
check('on twice: one poll', G.polls() == 10)
check('no KillTimer at all', G.KILLS == 0)
print('RESULT', 'ok' if not bad else '%d BAD' % bad)
raise SystemExit(bool(bad))
