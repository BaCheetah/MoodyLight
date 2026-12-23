-- MoodyLight dev prototype (night 14, block L2): new corner shadow and more bounce light only inside buildings.
-- Needs the dev pak (ML_LIVE 1). Installed as a mod of its own by tools/play.py, not released yet, nothing is saved.
-- Inside = the player stands in an area with the label "interior" (also used by MoodyWeather). The state is polled
-- every POLL_MS; only while it changes a short fade runs (FADE_MS in steps of STEP_MS).
-- Under a roof but outside the label = "under" (5 rays up, see M.Roof): logged for the marker in tools/light.ahk and
-- the inside-signal harvest, the light treats it as outside.
-- Console:mi_status, mi_on, mi_off, mi_set <bounce> <shadow %>, mi_force in|out|auto. Log tag [MoodyLight].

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

-- true / false, nil = cannot be told (no player, call missing): then nothing changes
function M.Inside()
	if M.force == "in" then return true elseif M.force == "out" then return false end
	local X = XGenAIModule
	if not player or not X or type(X.IsPointInAreaWithLabel) ~= "function" then return nil end
	local okP, pos = pcall(player.GetPos, player)
	if not okP or not pos then return nil end
	local ok, r = pcall(X.IsPointInAreaWithLabel, pos, "interior")
	if not ok then return nil end
	return r == true or r == 1
end

-- Roof over the head: rays from 1.75 m above the feet, straight up and tilted ~20 deg to four sides, ROOF_LEN m long,
-- against static objects (walls, roofs, rocks; whether tree crowns count is to be seen). Returns hits, nearest hit
-- in m; nil = cannot be told.
local ROOF_RAYS = { { 0, 0, 1 }, { 0.34, 0, 0.94 }, { -0.34, 0, 0.94 }, { 0, 0.34, 0.94 }, { 0, -0.34, 0.94 } }
local ROOF_LEN, ROOF_NEED = 20, 4
function M.Roof(p)
	local P = Physics
	if not P or type(P.RayWorldIntersection) ~= "function" or not ent_static or not player or not p then return nil end
	local from = { x = p.x, y = p.y, z = p.z + 1.75 }
	local hits = g_HitTable or {}
	local n, near = 0, nil
	for _, d in ipairs(ROOF_RAYS) do
		local dir = { x = d[1] * ROOF_LEN, y = d[2] * ROOF_LEN, z = d[3] * ROOF_LEN }
		local ok, c = pcall(P.RayWorldIntersection, from, dir, 1, ent_static, player.id, nil, hits)
		if ok and c and c > 0 then
			n = n + 1
			local dist = hits[1] and hits[1].dist
			if dist and (not near or dist < near) then near = dist end
		end
	end
	return n, near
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

function M.Fade()
	M.fadeTimer = nil
	local goal = M.goal or 0
	local d = STEP_MS / FADE_MS
	local w = M.w < goal and math.min(goal, M.w + d) or math.max(goal, M.w - d)
	M.Write(w)
	if math.abs(w - goal) > 1e-4 then M.fadeTimer = Script.SetTimer(STEP_MS, M.Fade) end
end

function M.Check(now)
	if not M.on or not M.ReadBase() then return end
	local inside = M.Inside()
	if inside == nil then return end
	local p = player and player:GetPos() or { x = 0, y = 0, z = 0 }
	local where, roof = inside and "inside" or "outside", ""
	if M.force == "auto" then
		local n, near = M.Roof(p)
		if n then
			roof = string.format(", roof %d/%d", n, #ROOF_RAYS) .. (near and string.format(" %.1f m", near) or "")
			if not inside and n >= ROOF_NEED then where = "under" end
		end
	end
	if where ~= M.where or now then log("%s at %.1f %.1f %.1f%s", where, p.x, p.y, p.z, roof) end
	M.where = where
	local goal = inside and 1 or 0
	if goal == M.goal and not now then return end
	M.goal = goal
	if now then return M.Write(goal) end
	if not M.fadeTimer then M.Fade() end
end

function M.Poll()
	M.timer = nil
	local ok, err = pcall(M.Check)
	if not ok and err ~= M.lastErr then M.lastErr = err; log("error: %s", tostring(err)) end
	M.Arm()
end

function M.Arm()
	if M.timer then pcall(Script.KillTimer, M.timer) end
	M.timer = Script.SetTimer(POLL_MS, M.Poll)
end

function M.Stop()
	if M.timer then pcall(Script.KillTimer, M.timer) end
	if M.fadeTimer then pcall(Script.KillTimer, M.fadeTimer) end
	M.timer, M.fadeTimer, M.goal, M.where = nil, nil, nil, nil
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

function M.Status()
	log("status: %s, force %s, weight %.2f", M.on and "on" or "off", M.force, M.w)
	log("  bounce x %g, shadow %g %%, inside %s", M.bounce, M.shadow, tostring(M.Inside()))
	local n, near = M.Roof(player and player:GetPos())
	log("  roof %s/%d rays, nearest %s m", tostring(n), #ROOF_RAYS, near and string.format("%.1f", near) or "-")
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
	M.timer, M.fadeTimer = nil, nil
	if M.on then M.Check(true); M.Arm() end
end

if not M.registered then
	M.registered = true
	pcall(UIAction.RegisterEventSystemListener, M, "System", "OnGameplayStarted", "OnGameplayStarted")
	System.AddCCommand("mi_status", "MoodyInside.Status()", "MoodyLight dev: state")
	System.AddCCommand("mi_on", "MoodyInside.On()", "MoodyLight dev: effect inside buildings")
	System.AddCCommand("mi_off", "MoodyInside.Off()", "MoodyLight dev: values as the game had them")
	System.AddCCommand("mi_set", "MoodyInside.Set('%line')", "MoodyLight dev: <bounce> <shadow %>")
	System.AddCCommand("mi_force", "MoodyInside.Force('%line')", "MoodyLight dev: in | out | auto")
end
log("loaded: mi_status, mi_on, mi_off, mi_set, mi_force")
if M.on then M.Stop(); M.Check(true); M.Arm() end
