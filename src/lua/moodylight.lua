-- MoodyLight: light for dark rooms by engine dials (docs/FINDINGS.md sections 31-37), and a switch for the shaders in
-- Engine/MoodyLight.pak (sections 38-40). Without the pak the dial "leak" does nothing.
--   room    e_svoTI_PropagationBooster: how far bounced light travels; light for dark corners, the open air stays as it is
--   window  wh_e_ReflexLightDiffuseMultiplier: the game's own daylight at windows and doors, x the game's value; read when a
--           light is loaded, so it is written at the game start (a change while playing loads the lights near by again)
--   face    r_3PLAverageIlluminanceAttenuationMin: floor of the game's own light on people, which a dark room turns off
--   shadow  e_svoTI_SSAOAmount: share of the game's contact shadow, ONLY INSIDE rooms (outside less of it only costs black)
--   leak    e_svoTI_Troposphere_Layer1_Rand: a value the game leaves at 0 and does not use; our shader reads it: 1 = daylight
--           no longer leaks through thin walls into corners, 0 = as the game. The sky part of the pak has no switch.
--           Under a roof of cloth it is 0: tent cloth is bright and near as well, the limit took its honest light (44, 45)
--   sky,sun e_svoTI_IndoorSkyMultiplier / SunMultiplier, OUTSIDE only: the game takes some yards and lanes for a room and turns
--           the daylight in the bounce down to a fifth there (section 41). Ours is 1 = no cut, inside rooms the game's value
-- Inside = a closed room around the CAMERA (quest scenes park the player elsewhere): 13 rays up and 12 to the sides against
-- static objects, or the area label "interior" with a roof above. 79 of 79 rooms, 0 of 100 open places (sections 24, 28, 29;
-- tests/test_switch.py). Polled every POLL_MS; only while the state changes a short fade runs (FADE_MS in steps of STEP_MS).
-- A roof without walls = "under": logged for the marker in tools/light.ahk, the light treats it as outside.
-- Nothing is saved, no quality cvar is touched, a dial another mod has set is left alone.
-- Console: mi_status, mi_why, mi_on, mi_off, mi_set room|window|face|shadow|leak|sky|sun <value>, mi_force in|out|auto. Log tag [MoodyLight].

MoodyLight = MoodyLight or {}
local M = MoodyLight
local TAG = "[MoodyLight] "
local POLL_MS, FADE_MS, STEP_MS = 2000, 3000, 250
-- game = the value the game starts with (another one belongs to another mod); rel = our value is a factor on it
local DIALS = {
	{ id = "room", cvar = "e_svoTI_PropagationBooster", game = 1, value = 1.2, low = 1, high = 2 },
	{ id = "window", cvar = "wh_e_ReflexLightDiffuseMultiplier", game = 0.56, value = 2, low = 0.5, high = 3, rel = true, early = true },
	{ id = "face", cvar = "r_3PLAverageIlluminanceAttenuationMin", game = 0.0015, value = 0.01, low = 0, high = 0.1 },
	{ id = "shadow", cvar = "e_svoTI_SSAOAmount", game = 1, value = 0.8, low = 0.3, high = 1, rel = true, inside = true },
	{ id = "leak", cvar = "e_svoTI_Troposphere_Layer1_Rand", game = 0, value = 1, low = 0, high = 1, tent = true },
	{ id = "sky", cvar = "e_svoTI_IndoorSkyMultiplier", game = 0.2, value = 1, low = 0, high = 1, outside = true },
	{ id = "sun", cvar = "e_svoTI_IndoorSunMultiplier", game = 0.3, value = 1, low = 0, high = 1, outside = true },
}
local WINDOW_RADIUS = 60

M.dial = M.dial or {}           -- per id: value (ours), base (the game's), forced (mi_set took it over), said (told once)
M.w = M.w or 0                  -- 0 = outside, 1 = inside
M.t = M.t or 0                  -- 1 = under a roof of cloth (leak only)
M.force = M.force or "auto"
if M.on == nil then M.on = true end

local function emit(s)
	local first = true
	while #TAG + (first and 0 or 2) + #s > 80 do
		local cut = 80 - #TAG - (first and 0 or 2)
		for i = cut, 20, -1 do if s:sub(i, i) == " " then cut = i break end end
		System.LogAlways(TAG .. (first and "" or "  ") .. s:sub(1, cut))
		s, first = s:sub(cut + 1), false
	end
	System.LogAlways(TAG .. (first and "" or "  ") .. s)
end
local function log(fmt, ...) emit(string.format(fmt, ...)) end

local function get(name)
	local ok, v = pcall(System.GetCVar, name)
	return ok and tonumber(v) or nil
end

local function state(d)
	local s = M.dial[d.id] or { value = d.value }
	M.dial[d.id] = s
	return s
end

-- May we write this dial? The value found first is kept and comes back with mi_off. A value that is neither ours nor the game's
-- belongs to somebody else (Enhanced Global Illumination uses the room dial): we stay away and say so once.
local function ours(d)
	local s = state(d)
	local now = get(d.cvar)
	if not now then
		if not s.said then s.said = true log("%s: this game has no %s", d.id, d.cvar) end
		return nil
	end
	if s.base == nil then s.base = now end
	if math.abs(s.base - d.game) > 1e-3 * math.max(d.game, 0.1) and not s.forced then
		if not s.said then
			s.said = true
			log("%s: %s is %g already, another mod sets it, left alone", d.id, d.cvar, s.base)
			log("mi_set %s <value> takes it over", d.id)
		end
		return nil
	end
	return s
end

-- weight: 1 = our value, 0 = the game's
local function write(d, weight)
	local s = ours(d)
	if not s then return false end
	local goal = d.rel and s.base * s.value or s.value
	local v = weight >= 1 and goal or weight <= 0 and s.base or s.base + (goal - s.base) * weight
	if math.abs(get(d.cvar) - v) <= 1e-4 * math.max(math.abs(v), 1e-3) then return false end     -- is it already
	pcall(System.SetCVar, d.cvar, v)
	return true
end

-- window lights take the factor when they are loaded: those near the player are loaded again
local function reloadWindows()
	local ok, p = pcall(function() return player:GetWorldPos() end)
	if not ok or not p then return end
	for _, e in ipairs(System.GetEntitiesByClass("ReflexLight") or {}) do
		pcall(function()
			local q = e:GetWorldPos()
			if e.bActive and (q.x - p.x) ^ 2 + (q.y - p.y) ^ 2 + (q.z - p.z) ^ 2 < WINDOW_RADIUS ^ 2 then e:OnPropertyChange() end
		end)
	end
end

-- how much of our value a dial gets right now; a leak set by hand stands in tents too
local function weight(d)
	if not M.on then return 0 end
	if d.inside then return M.w end
	if d.outside then return 1 - M.w end
	if d.tent and not state(d).forced then return 1 - M.t end
	return 1
end

-- every dial at its place; the window lights near by take a new value only when they are loaded again
function M.Apply()
	for _, d in ipairs(DIALS) do if write(d, weight(d)) and d.early then reloadWindows() end end
end

-- Rays from the eye: straight up, 4 tilted 20 deg, 8 tilted 45 deg; 12 to the sides every 30 deg.
local UP_LEN, SIDE_LEN = 25, 20
local UP, SIDE = { { 0, 0, UP_LEN } }, {}
for i = 0, 3 do local a = i * math.pi / 2 UP[#UP + 1] = { 8.5 * math.cos(a), 8.5 * math.sin(a), 23.5 } end
for i = 0, 7 do local a = i * math.pi / 4 UP[#UP + 1] = { 17.7 * math.cos(a), 17.7 * math.sin(a), 17.7 } end
for i = 0, 11 do local a = i * math.pi / 6 SIDE[#SIDE + 1] = { SIDE_LEN * math.cos(a), SIDE_LEN * math.sin(a), 0 } end
-- in: at least IN_UP and IN_SIDE rays hit; out again only below OUT_UP or OUT_SIDE, so a doorway does not flicker. A wider
-- margin (10 / 9) kept "inside" under deep eaves right after leaving a house (night 15).
local IN_UP, IN_SIDE, OUT_UP, OUT_SIDE, ROOF_NEED = 12, 11, 12, 10, 4
-- With the label the roof may have gaps (open roof frames: the bathhouse in Kuttenberg, 6-9 of 13 up); a ruin has 6 of 13.
local LABEL_UP, LABEL_OUT_UP = 8, 6
-- Under a full roof one more open side is allowed before a room ends (hall of the Ratajice fortress: 9 of 12).
local HOLD_SIDE = 9

-- What tells a tent from a room: the stuff of its roof. 3 of the 5 roof rays on cloth = tent (9 of 9 tents, 0 of 79 rooms), a
-- tent ends below 2.
local CLOTH = { mat_fabric_items = true, mat_fabric = true, mat_player_only = true }
local TENT_IN, TENT_OUT = 3, 2
-- In the open a tent counts from some metres away (one ray up at each of 16 points around), else it is dark for the seconds the
-- poll and the fade need after stepping in. It costs nothing: under the open sky the limit changes next to nothing (44). Not under
-- a full roof: a room with its door open reads as "under" (k089, cloth in front of the house).
local NEAR = {}
for _, r in ipairs({ 3, 6 }) do for i = 0, 7 do local a = i * math.pi / 4 NEAR[#NEAR + 1] = { r * math.cos(a), r * math.sin(a) } end end
local NEAR_HOLD = 3             -- polls without cloth before we believe that it is gone

-- rays that hit something, and how many of them hit cloth
local function count(from, rays, last)
	local hits, n, cloth = g_HitTable or {}, 0, 0
	for i = 1, last or #rays do
		local d = rays[i]
		local ok, c = pcall(Physics.RayWorldIntersection, from, { x = d[1], y = d[2], z = d[3] }, 1, ent_static, player.id, nil, hits)
		if ok and c and c > 0 then
			n = n + 1
			local okS, name = pcall(System.GetSurfaceTypeNameById, hits[1] and hits[1].surface)
			if okS and CLOTH[name] then cloth = cloth + 1 end
		end
	end
	return n, cloth
end

-- where the picture is taken from: the camera, else the player's head
function M.Eye()
	local ok, c = pcall(System.GetViewCameraPos)
	if ok and type(c) == "table" and (c.x ~= 0 or c.y ~= 0) then return c end
	local okP, p = pcall(player.GetPos, player)
	if okP and p then return { x = p.x, y = p.y, z = p.z + 1.65 } end
end

-- every signal at the eye; nil = cannot be told (no player, a call is missing): then nothing changes
function M.Look()
	if not player or not Physics or type(Physics.RayWorldIntersection) ~= "function" or not ent_static then return nil end
	local e = M.Eye()
	if not e then return nil end
	local s = { eye = e }
	s.roof, s.cloth = count(e, UP, 5)
	s.up, s.side = count(e, UP), (count({ x = e.x, y = e.y, z = e.z - 0.15 }, SIDE))
	local ok, r = pcall(function() return XGenAIModule.IsPointInAreaWithLabel({ x = e.x, y = e.y, z = e.z - 1.3 }, "interior") end)
	s.label = ok and (r == true or r == 1)
	return s
end

-- "inside" | "under" | "outside"; was = the state before (for the doorway)
function M.Judge(s, was)
	if s.label and s.roof >= ROOF_NEED then return "inside" end
	if s.up >= IN_UP and s.side >= IN_SIDE then return "inside" end
	if s.label and s.up >= (was == "inside" and LABEL_OUT_UP or LABEL_UP) and s.side >= IN_SIDE then return "inside" end
	if was == "inside" and s.up >= OUT_UP and s.side >= OUT_SIDE then return "inside" end
	if was == "inside" and s.up >= #UP and s.side >= HOLD_SIDE then return "inside" end
	return s.roof >= ROOF_NEED and "under" or "outside"
end

function M.Tent(s, was) return s.cloth >= (was and TENT_OUT or TENT_IN) end

-- is there a roof of cloth around us?
function M.Near(e)
	for _, q in ipairs(NEAR) do
		local _, cloth = count({ x = e.x + q[1], y = e.y + q[2], z = e.z - 0.6 }, UP, 1)
		if cloth > 0 then return true end
	end
	return false
end

local function say(s)
	return string.format("up %d/%d walls %d/%d cloth %d label %s", s.up, #UP, s.side, #SIDE, s.cloth, s.label and "yes" or "no")
end

-- the dials that ask where we are: w = how far inside, t = how far in a tent
function M.Write(w, t)
	M.w, M.t = w, t
	for _, d in ipairs(DIALS) do if d.inside or d.outside or d.tent then write(d, weight(d)) end end
end

-- Timers are never killed: ids start again at 1 when a save is loaded, an old id may be another mod's new timer. A timer of
-- ours that is no longer wanted finds a newer generation number and ends itself.
local function step(v, goal)
	local d = STEP_MS / FADE_MS
	return v < goal and math.min(goal, v + d) or math.max(goal, v - d)
end
function M.Fade(gen)
	if gen ~= M.fadeGen then return end
	local w, t = M.goal or 0, M.tentGoal or 0
	M.Write(step(M.w, w), step(M.t, t))
	M.fadeAt = os.clock()
	M.fading = math.abs(M.w - w) + math.abs(M.t - t) > 1e-4
	if M.fading then Script.SetTimer(STEP_MS, function() M.Fade(gen) end) end
end

function M.EndFade() M.fadeGen, M.fading = (M.fadeGen or 0) + 1, false end

function M.Check(now)
	if not M.on then return end
	local s = M.Look()
	if not s then return end
	local where, tent = M.Judge(s, M.where), M.Tent(s, M.tent)
	if M.force ~= "auto" then where, tent = M.force == "in" and "inside" or "outside", false end
	if where ~= M.where or tent ~= M.tent or now then
		log("%s at %.1f %.1f %.1f, %s%s", where, s.eye.x, s.eye.y, s.eye.z, tent and "tent, " or "", say(s))
	end
	M.where, M.tent = where, tent
	M.near = where ~= "inside" and s.up < IN_UP and M.force == "auto" and (M.Near(s.eye) and NEAR_HOLD or math.max((M.near or 0) - 1, 0)) or 0
	local goal, tentGoal = where == "inside" and 1 or 0, (tent or M.near > 0) and 1 or 0
	local stuck = M.fading and os.clock() - M.fadeAt > 2     -- its timer is gone (or the game was paused): start again
	if goal == M.goal and tentGoal == M.tentGoal and not now and not stuck then return end
	M.goal, M.tentGoal = goal, tentGoal
	if now then M.EndFade() return M.Write(goal, tentGoal) end
	if stuck or not M.fading then M.EndFade() M.Fade(M.fadeGen) end
end

function M.Poll(gen)
	if gen ~= M.gen then return end
	M.polledAt = os.clock()
	local ok, err = pcall(M.Check)
	if not ok and err ~= M.lastErr then M.lastErr = err; log("error: %s", tostring(err)) end
	Script.SetTimer(POLL_MS, function() M.Poll(gen) end)
end

function M.Arm()
	M.gen, M.polledAt = (M.gen or 0) + 1, os.clock()
	local gen = M.gen
	Script.SetTimer(POLL_MS, function() M.Poll(gen) end)
end

-- After a load: does the poll run? Timers stand still while the game is paused, os.clock does not, so a poll that looks dead
-- gets one more round (seen 2026-12-23: false alarm when the pause menu closed).
local function dead() return M.on and os.clock() - (M.polledAt or 0) > 2.5 * POLL_MS / 1000 end
function M.Watch(ms)
	Script.SetTimer(ms, function()
		if not dead() then return end
		local seen = M.polledAt
		Script.SetTimer(1.5 * POLL_MS, function()
			if not M.on or M.polledAt ~= seen then return end
			log("timer lost, started again")
			M.Arm()
		end)
	end)
end

function M.Stop()
	M.EndFade()
	M.gen, M.goal, M.tentGoal, M.where, M.tent, M.near = (M.gen or 0) + 1, nil, nil, nil, nil, nil
end

function M.On() M.on = true; M.Check(true); M.Apply(); M.Arm(); M.Status() end
function M.Off() M.on = false; M.Stop(); M.Write(0, 0); M.Apply(); M.Status() end

function M.Set(line)
	local id, num = tostring(line or ""):gsub('"', ""):match("^%s*(%a+)%s+([%d%.]+)%s*$")
	local v = tonumber(num)
	for _, d in ipairs(DIALS) do
		if d.id == id and v then
			local s = state(d)
			s.value, s.forced = math.max(d.low, math.min(d.high, v)), true
			if M.on then M.Apply() end
			return M.Status()
		end
	end
	for _, d in ipairs(DIALS) do log("usage: mi_set %s <%g-%g>", d.id, d.low, d.high) end
end

function M.Force(line)
	local f = tostring(line or ""):gsub('"', ""):gsub("%s+", "")
	if f ~= "in" and f ~= "out" and f ~= "auto" then return log("usage: mi_force in | out | auto") end
	M.force = f
	log("force: %s", f)
	M.Check()
end

function M.Why()
	local s = M.Look()
	if not s then return log("  cannot tell where the camera is") end
	log("  %s%s: %s", M.Judge(s, M.where), M.Tent(s, M.tent) and ", tent" or (M.near or 0) > 0 and ", tent near by" or "", say(s))
	local p = player:GetPos()
	log("  camera %.1f %.1f %.1f, player %.1f %.1f %.1f", s.eye.x, s.eye.y, s.eye.z, p.x, p.y, p.z)
end

-- Is our engine pak the one the game reads? The shader source of the pak that wins can be read from here, only ours holds the
-- word MlLeak. nil = the game did not give the file.
function M.Pak()
	local ok, s = pcall(System.LoadTextFile, "Shaders/HWScripts/CryFX/Total_Illumination.cfx")
	if not ok or type(s) ~= "string" or s == "" then return nil end
	return s:find("MlLeak", 1, true) ~= nil
end

function M.Status()
	log("status: %s, force %s, weight %.2f", M.on and "on" or "off", M.force, M.w)
	if M.Pak() == false then
		log("  HALF ON: the game does not read MoodyLight.pak.")
		log("  Data\\pak.cfg needs the line engine\\MoodyLight.pak")
	end
	for _, d in ipairs(DIALS) do
		local s = state(d)
		log("  %s %s%g%s: now %s, game %s", d.id, d.rel and "x" or "", s.value, d.inside and " inside" or d.outside and " outside" or d.tent and " not in tents" or "", tostring(get(d.cvar)), tostring(s.base))
	end
	M.Why()
end

-- timers die when a save is loaded: arm again and jump to the right state
function M:OnGameplayStarted()
	M.EndFade()
	if not M.on then return end
	M.Check(true)      -- first: the dials that ask where we are go straight to their place
	M.Apply()
	M.Arm()
	-- a mod that kills its own old id may hit our new timer
	for _, ms in ipairs({ 6000, 10000, 16000, 35000 }) do M.Watch(ms) end
end

if not M.registered then
	M.registered = true
	pcall(UIAction.RegisterEventSystemListener, M, "System", "OnGameplayStarted", "OnGameplayStarted")
	System.AddCCommand("mi_status", "MoodyLight.Status()", "MoodyLight: state")
	System.AddCCommand("mi_why", "MoodyLight.Why()", "MoodyLight: inside or not, and why")
	System.AddCCommand("mi_on", "MoodyLight.On()", "MoodyLight: more light in dark rooms")
	System.AddCCommand("mi_off", "MoodyLight.Off()", "MoodyLight: as the game")
	System.AddCCommand("mi_set", "MoodyLight.Set('%line')", "MoodyLight: room|window|face|shadow|leak|sky|sun <value>")
	System.AddCCommand("mi_force", "MoodyLight.Force('%line')", "MoodyLight: in | out | auto")
	-- before the level loads, so every window light is loaded with it
	if M.on then for _, d in ipairs(DIALS) do if d.early then write(d, 1) end end end
end
log("loaded: mi_status, mi_why, mi_on, mi_off, mi_set, mi_force")
if player and M.on then M.Stop(); M.Check(true); M.Apply(); M.Arm() end
