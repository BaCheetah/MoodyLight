-- MoodyLight dev prototype (night 14, block L2): new corner shadow and more bounce light only inside buildings.
-- Needs the dev pak (ML_LIVE 1). Installed as a mod of its own by tools/play.py, not released yet, nothing is saved.
-- Inside = a closed room around the CAMERA (quest scenes park the player elsewhere): 13 rays up and 12 to the sides
-- against static objects, or the area label "interior" with a roof above. Night 15: 79 of 79 rooms, 0 of 100 open places;
-- the label alone 45 of 79 (docs/FINDINGS.md sections 24, 28, 29; tests/test_switch.py). The state is polled every POLL_MS; only
-- while it changes a short fade runs (FADE_MS in steps of STEP_MS).
-- A roof without walls = "under": logged for the marker in tools/light.ahk, the light treats it as outside.
-- Console: mi_why, mi_status, mi_on, mi_off, mi_set <bounce> <shadow %>, mi_force in|out|auto. Log tag [MoodyLight].

MoodyInside = MoodyInside or {}
local M = MoodyInside
local TAG = "[MoodyLight] "
local POLL_MS, FADE_MS, STEP_MS = 2000, 3000, 250
local MODE, PART, GI = "r_ssdoFadeoutBegin", "r_ssdoFadeoutEnd", "e_svoTI_DiffuseAmplifier"
local CVARS = { MODE, PART, GI }

M.bounce = M.bounce or 1.15     -- factor on the value found at the start (night 14 winner with pak b50p10; x2 lifted lit parts, FINDINGS §11-12)
M.shadow = M.shadow or 100      -- strength of the new shadow in %
M.w = M.w or 0                  -- 0 = as the game, 1 = full effect
M.force = M.force or "auto"
if M.on == nil then M.on = true end

local function log(fmt, ...) System.LogAlways(TAG .. string.format(fmt, ...)) end

local function get(name)
	local _, v = pcall(System.GetCVar, name)
	return tonumber(v)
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

local function count(from, rays, last)
	local hits, n = g_HitTable or {}, 0
	for i = 1, last or #rays do
		local d = rays[i]
		local ok, c = pcall(Physics.RayWorldIntersection, from, { x = d[1], y = d[2], z = d[3] }, 1, ent_static, player.id, nil, hits)
		if ok and c and c > 0 then n = n + 1 end
	end
	return n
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
	local s = { eye = e, roof = count(e, UP, 5), up = count(e, UP), side = count({ x = e.x, y = e.y, z = e.z - 0.15 }, SIDE) }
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

local function say(s)
	return string.format("up %d/%d walls %d/%d label %s", s.up, #UP, s.side, #SIDE, s.label and "yes" or "no")
end

-- The shader's dial: MODE 2001 = the game's shadow, 2005 = new shadow; PART 4001..4100 = strength. 4000 would read as
-- full strength, so a strength below 1 % goes to the game's shadow instead.
function M.Write(w)
	M.w = w
	local part = math.floor(w * M.shadow + 0.5)
	pcall(System.SetCVar, MODE, part >= 1 and 2005 or 2001)
	pcall(System.SetCVar, PART, 4000 + math.max(part, 1))
	pcall(System.SetCVar, GI, M.base[GI] * (1 + (M.bounce - 1) * w))
end

-- The game's picture. The start value 2000 of MODE is not it: without a dial value the dev pak falls back to ML_MODE
-- (new shadow on), so MODE goes to 2001 = the game's shadow.
function M.Restore()
	if not M.base then return end
	for _, n in ipairs(CVARS) do pcall(System.SetCVar, n, M.base[n]) end
	pcall(System.SetCVar, MODE, 2001)
end

-- Timers are never killed: ids start again at 1 when a save is loaded, an old id may be another mod's new timer. A timer of
-- ours that is no longer wanted finds a newer generation number and ends itself.
function M.Fade(gen)
	if gen ~= M.fadeGen then return end
	local goal = M.goal or 0
	local d = STEP_MS / FADE_MS
	local w = M.w < goal and math.min(goal, M.w + d) or math.max(goal, M.w - d)
	M.Write(w)
	M.fadeAt = os.clock()
	M.fading = math.abs(w - goal) > 1e-4
	if M.fading then Script.SetTimer(STEP_MS, function() M.Fade(gen) end) end
end

function M.EndFade() M.fadeGen, M.fading = (M.fadeGen or 0) + 1, false end

function M.Check(now)
	if not M.on or not M.ReadBase() then return end
	local s = M.Look()
	if not s then return end
	local where = M.Judge(s, M.where)
	if M.force ~= "auto" then where = M.force == "in" and "inside" or "outside" end
	if where ~= M.where or now then log("%s at %.1f %.1f %.1f, %s", where, s.eye.x, s.eye.y, s.eye.z, say(s)) end
	M.where = where
	local goal = where == "inside" and 1 or 0
	local stuck = M.fading and os.clock() - M.fadeAt > 2     -- its timer is gone (or the game was paused): start again
	if goal == M.goal and not now and not stuck then return end
	M.goal = goal
	if now then M.EndFade() return M.Write(goal) end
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
	M.gen, M.goal, M.where = (M.gen or 0) + 1, nil, nil
end

function M.On() M.on = true; M.Check(true); M.Arm(); M.Status() end
function M.Off() M.on = false; M.Stop(); M.w = 0; M.Restore(); M.Status() end

function M.Set(line)
	local b, s = tostring(line or ""):gsub('"', ""):match("^%s*([%d%.]+)%s+([%d%.]+)")
	if not b then return log("usage: mi_set <bounce> <shadow %%>") end
	M.bounce, M.shadow = tonumber(b), math.max(0, math.min(100, tonumber(s)))
	if M.base then M.Write(M.w) end
	M.Status()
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
	log("  %s: %s", M.Judge(s, M.where), say(s))
	local p = player:GetPos()
	log("  camera %.1f %.1f %.1f, player %.1f %.1f %.1f", s.eye.x, s.eye.y, s.eye.z, p.x, p.y, p.z)
end

function M.Status()
	log("status: %s, force %s, weight %.2f", M.on and "on" or "off", M.force, M.w)
	log("  bounce x %g, shadow %g %%", M.bounce, M.shadow)
	M.Why()
	for _, n in ipairs(CVARS) do log("  %s = %s (start %s)", n, tostring(get(n)), tostring(M.base and M.base[n])) end
end

-- The start values: the bounce light reads 0 until a level is loaded (measured 2026-12-20), so a value found in the
-- main menu would switch it off. Read once, at the first gameplay start or on a hotload while playing.
function M.ReadBase()
	if M.base then return true end
	local gi = get(GI)
	if not player or not gi or gi <= 0 then return false end
	M.base = {}
	for _, n in ipairs(CVARS) do M.base[n] = get(n) end
	log("start values: %s %s, bounce %s", tostring(M.base[MODE]), tostring(M.base[PART]), tostring(M.base[GI]))
	return true
end

-- timers die when a save is loaded: arm again and jump to the right state
function M:OnGameplayStarted()
	M.EndFade()
	if not M.on then return end
	M.Check(true)
	M.Arm()
	-- a mod that kills its own old id may hit our new timer
	for _, ms in ipairs({ 6000, 10000, 16000, 35000 }) do M.Watch(ms) end
end

if not M.registered then
	M.registered = true
	pcall(UIAction.RegisterEventSystemListener, M, "System", "OnGameplayStarted", "OnGameplayStarted")
	System.AddCCommand("mi_status", "MoodyInside.Status()", "MoodyLight dev: state")
	System.AddCCommand("mi_why", "MoodyInside.Why()", "MoodyLight dev: inside or not, and why")
	System.AddCCommand("mi_on", "MoodyInside.On()", "MoodyLight dev: effect inside buildings")
	System.AddCCommand("mi_off", "MoodyInside.Off()", "MoodyLight dev: values as the game had them")
	System.AddCCommand("mi_set", "MoodyInside.Set('%line')", "MoodyLight dev: <bounce> <shadow %>")
	System.AddCCommand("mi_force", "MoodyInside.Force('%line')", "MoodyLight dev: in | out | auto")
end
log("loaded: mi_why, mi_status, mi_on, mi_off, mi_set, mi_force")
if M.on then M.Stop(); M.Check(true); M.Arm() end
