-- Debug warp for Suzumiya Haruhi no Tomadoi (PS2, SLPS-25822).
-- From a cold boot, intercepts ChangeMode (0x001794E0) when mc_boot_check_proc exits to bumper_enter
-- and jumps directly to any mode, event script, minigame, worktable, weekly result, or string id.
--
-- Usage:
--   emu.py ISO --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='title'" --frames 900 --sheet
--   emu.py ISO --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='ev_000010'" --frames 1200
--   emu.py ISO --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='str_000010_5'" --frames 1200
--
-- SCENE may be a named entry in SCENES, or a raw form:
--   ev_<NNNNNN>          load event/evNNNNNN.bin directly in mode_event
--   str_<NNNNNN>_<IDX>   load event/evNNNNNN.bin and force EventMsg_SetString to string index IDX
--   mode_<HEX4>          jump directly to mode descriptor 0x002E<HEX4>
--
-- Optional --var flags:
--   AFTER='120 circle down*2/40'  button presses queued after the warp fires
--   WEEK=0..3, DAY=0..6           set week/day in GameState (*(0x002E5080)+2/+3)
--   UNLOCK=1                      unlock all 109 gallery CGs, 6 minigames (Good+Bad), OP/ED movies
--   FAST=1                        instant text typing in EventMsg_Step
--   GOD=1                         keep SOS Brigade motivation/stats high
--   SCENE_FLAG / SCENE_VAL        passed by scene_states.py regen (logs SCENE_OK / SCENE_FAIL)

local CHANGE_MODE  = 0x001794E0
local PROC_MGR_PTR = 0x002E5064  -- *( *(0x2E5064) ) + 0x50 = current mode descriptor
local GAMESTATE_P  = 0x002E5080  -- *(0x2E5080) = 0x1D7C-byte game state struct
local SYSDATA_P    = 0x002E5370  -- *(0x2E5370) = 0x584-byte system/gallery struct
local WORKTABLE_P  = 0x002E5098  -- non-zero while worktable (wtmain) is active
local RESULT_P     = 0x002E51D8  -- non-zero while weekly result (rsltmain) is active
local EV_SCHED_PC  = 0x0018548C  -- right after 0x1855b0 sets event ID at 0x38($sp)
local EV_MSG_SET   = 0x00171650  -- EventMsg_SetString(this, tbl, box, str_idx)
local EV_MSG_STEP  = 0x00171700  -- EventMsg_Step(this, box)
local EV_STATE_B   = 0x002E4FB8  -- event engine state byte (2 = running)
local ALLCLEAR_CHK = 0x002BFFF0  -- bnel $v0, $zero, 0x2c0008 (after all-clear check 0x2c02d0)
local RSLT_CHK     = 0x001FCA54  -- beql $s1, $zero, 0x1fcaa4 (weekly_result task count check)

-- Mode descriptor addresses in .sdata (SLPS_258.22)
local M = {
  bumper       = 0x002E4BC0,
  title        = 0x002E4C60,
  options      = 0x002E4BD8,
  gallery      = 0x002E4C38,
  save         = 0x002E4B18,
  ending_save  = 0x002E4B20,
  load         = 0x002E4B28,
  eyecatch     = 0x002E4B40,
  progress     = 0x002E4CB8,
  panel        = 0x002E4CD8,
  status       = 0x002E4CC8,
  staffroll    = 0x002E4C50,
  allclear     = 0x002E4CE0,
  event        = 0x002E4C78,
  movie        = 0x002E4C80,
  minigame     = 0x002E4C88,
  mg_board     = 0x002E4A20,
  mg_card_good = 0x002E4A28,
  mg_card_bad  = 0x002E4A30,
  mg_rpg       = 0x002E4A48,
  mg_rpg_good  = 0x002E4A50,
  mg_rpg_bad   = 0x002E4A58,
  mg_srpg      = 0x002E4AA0,
  mg_pslg      = 0x002E4AF0,
  mg_lslg      = 0x002E4B68,
}

-- Named scene table:
--   mode   = descriptor address (0x002E4xxx)
--   args   = optional {arg0, arg1, arg2} passed via old_proc+0x4C..0x54 -> pm+0x5C..0x64
--   ev     = optional event ID injected at EV_SCHED_PC (0..910000, 999998=weekly_result, 999999=worktable)
--   str    = optional forced EventMsg_SetString index
--   after  = optional button sequence string after warp
--   unlock = true to unlock all gallery items
--   week/day = optional GameState week/day
local SCENES = {
  bumper              = { mode = M.bumper },
  title               = { mode = M.title },
  title_cleared       = { mode = M.title, unlock = true },
  options             = { mode = M.options },
  gallery             = { mode = M.gallery, unlock = true, after = "340 left 30 circle 90" },
  gallery_album       = { mode = M.gallery, unlock = true, after = "340 left 30 circle 90 circle 90" },
  gallery_movies      = { mode = M.gallery, unlock = true, after = "340 left 30 circle 90 down 30 circle 90" },
  gallery_games       = { mode = M.gallery, unlock = true, after = "340 left 30 circle 90 down 30 down 30 circle 90" },
  save                = { mode = M.save },
  ending_save         = { mode = M.ending_save },
  load                = { mode = M.load },
  eyecatch            = { mode = M.eyecatch, week = 1, day = 2 },
  progress            = { mode = M.progress, week = 2, day = 3 },
  panel               = { mode = M.panel, week = 2, day = 3 },
  status              = { mode = M.status, week = 1, day = 2 },
  staffroll           = { mode = M.staffroll },
  allclear            = { mode = M.allclear, unlock = true, force_allclear = true },
  movie_op            = { mode = M.movie, args = { 0, 0, 0 } },
  movie_ed            = { mode = M.movie, args = { 1, 0, 0 } },
  -- Worktable & Weekly Result (run inside mode_event via sentinel IDs 999999 / 999998)
  worktable           = { mode = M.event, ev = 999999, week = 1, day = 1 },
  worktable_board     = { mode = M.event, ev = 999999, week = 1, day = 1, after = "440 circle 120" },
  worktable_task      = { mode = M.event, ev = 999999, week = 1, day = 1, after = "440 circle 120 circle 120" },
  weekly_result       = { mode = M.event, ev = 999998, week = 1, day = 6, force_result = true },
  -- All 6 minigames (Good + Bad variants) via mode_minigame(id, good=1|bad=0, sub)
  mg_rpg_good         = { mode = M.minigame, args = { 1, 1, 0 }, after = "260 start 120 start 120" },
  mg_rpg_bad          = { mode = M.minigame, args = { 1, 0, 0 } },
  mg_srpg_good        = { mode = M.minigame, args = { 2, 1, 0 } },
  mg_srpg_bad         = { mode = M.minigame, args = { 2, 0, 0 } },
  mg_pslg_good_haruhi = { mode = M.minigame, args = { 3, 1, 1 }, after = "260 start 120 start 120" },
  mg_pslg_good_mikuru = { mode = M.minigame, args = { 3, 1, 2 }, after = "260 start 120 start 120" },
  mg_pslg_good_yuki   = { mode = M.minigame, args = { 3, 1, 3 }, after = "260 start 120 start 120" },
  mg_pslg_bad_haruhi  = { mode = M.minigame, args = { 3, 0, 1 } },
  mg_pslg_bad_mikuru  = { mode = M.minigame, args = { 3, 0, 2 } },
  mg_pslg_bad_yuki    = { mode = M.minigame, args = { 3, 0, 3 } },
  mg_board_good       = { mode = M.minigame, args = { 4, 1, 0 }, after = "260 start 120 start 120" },
  mg_board_bad        = { mode = M.minigame, args = { 4, 0, 0 }, after = "260 start 120 start 120" },
  mg_card_good        = { mode = M.minigame, args = { 5, 1, 0 } },
  mg_card_bad         = { mode = M.minigame, args = { 5, 0, 0 } },
  mg_lslg_good        = { mode = M.minigame, args = { 6, 1, 0 }, after = "260 start 120 start 120" },
  mg_lslg_bad         = { mode = M.minigame, args = { 6, 0, 0 }, after = "260 start 120 start 120 circle 120" },
  -- Representative story / dialogue / ending / special event scenes
  ev_prologue         = { mode = M.event, ev = 10, after = "420 circle 100 circle 100 circle 100" },
  ev_rpg_intro        = { mode = M.event, ev = 10000, after = "220" },
  ev_weekend          = { mode = M.event, ev = 20000, after = "220" },
  ev_haruhi_work      = { mode = M.event, ev = 110001, after = "220" },
  ev_mikuru_work      = { mode = M.event, ev = 120001, after = "220" },
  ev_nagato_work      = { mode = M.event, ev = 130001, after = "220" },
  ev_koizumi_work     = { mode = M.event, ev = 140001, after = "220" },
  ev_midgame          = { mode = M.event, ev = 400000, after = "220" },
  ev_night_check      = { mode = M.event, ev = 800000, after = "220" },
  ev_climax           = { mode = M.event, ev = 900000, after = "220" },
}

local function rd32(a) return pcsx2.read32(a) & 0xffffffff end
local function rd16(a) return pcsx2.read16(a) & 0xffff end
local function rd8(a)  return pcsx2.read8(a) & 0xff end

local function seq(s)
  for w in s:gmatch("%S+") do
    local b, n, gap = w:match("^(%a+)%*(%d+)/(%d+)$")
    if tonumber(w) then
      L.press("-", tonumber(w))
    elseif b then
      for _ = 1, tonumber(n) do
        L.press(b, 8)
        L.press("-", tonumber(gap))
      end
    else
      L.press(w, 8)
      L.press("-", 40)
    end
  end
end

-- Parse SCENE
local spec = SCENE or ""
local cfg = nil
if spec ~= "" then
  if SCENES[spec] then
    cfg = SCENES[spec]
  else
    local ev_s, idx_s = spec:match("^str_(%d+)_(%d+)$")
    if ev_s then
      cfg = { mode = M.event, ev = tonumber(ev_s), str = tonumber(idx_s) }
    else
      local ev_only = spec:match("^ev_(%d+)$")
      if ev_only then
        cfg = { mode = M.event, ev = tonumber(ev_only) }
      else
        local hex4 = spec:match("^mode_(%x%x%x%x)$")
        if hex4 then
          cfg = { mode = 0x002E0000 | tonumber(hex4, 16) }
        else
          error("warp.lua: unknown SCENE " .. tostring(spec))
        end
      end
    end
  end
end

local function cur_mode_desc()
  local h = rd32(PROC_MGR_PTR)
  if h < 0x100000 or h >= 0x2000000 then return 0 end
  local pm = rd32(h)
  if pm < 0x100000 or pm >= 0x2000000 then return 0 end
  return rd32(pm + 0x50)
end

local function apply_unlocks()
  local sys = rd32(SYSDATA_P)
  if sys < 0x100000 or sys >= 0x2000000 then return end
  pcsx2.write32(sys + 0x08, 0xffffffff)
  pcsx2.write32(sys + 0x0c, 0xffffffff)
  pcsx2.write32(sys + 0x10, 0xffffffff)
  pcsx2.write32(sys + 0x14, 0x00001fff)
  for i = 0, 5 do
    pcsx2.write8(sys + 0x18 + i * 4, 0x7f)
    pcsx2.write8(sys + 0x18 + i * 4 + 1, 0xff)
  end
  pcsx2.write8(sys + 0x30, 0x03)
  pcsx2.write8(sys + 0x40, 3)
end

local function apply_gamestate(week, day)
  local gs = rd32(GAMESTATE_P)
  if gs < 0x100000 or gs >= 0x2000000 then return end
  if week ~= nil then pcsx2.write8(gs + 2, week & 0xff) end
  if day ~= nil then pcsx2.write8(gs + 3, day & 0xff) end
end

local function apply_cheats()
  if UNLOCK or (cfg and cfg.unlock) then
    apply_unlocks()
  end
  if GOD then
    local gs = rd32(GAMESTATE_P)
    if gs >= 0x100000 and gs < 0x2000000 then
      pcsx2.write32(gs + 8, 9999)
    end
  end
end

local warped = (cfg == nil)
local ev_injected = false

if cfg then
  local want_mode = cfg.mode
  local want_args = cfg.args
  local want_unlock = UNLOCK or cfg.unlock
  local want_week = WEEK or cfg.week
  local want_day = DAY or cfg.day
  local after_str = AFTER or cfg.after

  -- Intercept the very first transition out of mc_boot_check_proc (which targets bumper_enter 0x002E4BC0)
  L.on_exec(CHANGE_MODE, function()
    if warped then return end
    local a0 = pcsx2.get_reg("a0") & 0xffffffff
    if a0 ~= M.bumper then return end

    if want_unlock then apply_unlocks() end
    if want_week ~= nil or want_day ~= nil then apply_gamestate(want_week, want_day) end

    if want_mode ~= M.bumper then
      pcsx2.set_reg("a0", want_mode)
    end

    -- Pass mode arguments via current proc's return slots (+0x4C..+0x54), which 0x1792F0 copies to pm+0x5C..0x64
    if want_args then
      local h = rd32(PROC_MGR_PTR)
      if h >= 0x100000 and h < 0x2000000 then
        local pm = rd32(h)
        if pm >= 0x100000 and pm < 0x2000000 then
          local proc = rd32(pm + 0x54)
          if proc >= 0x100000 and proc < 0x2000000 then
            for i = 1, #want_args do
              pcsx2.write32(proc + 0x48 + i * 4, want_args[i])
            end
          end
          for i = 1, #want_args do
            pcsx2.write32(pm + 0x58 + i * 4, want_args[i])
          end
        end
      end
    end

    warped = true
    L.log(string.format("WARP %s mode=0x%08x frame %d", tostring(SCENE), want_mode, L.frame))
    if after_str then seq(after_str) end
  end)

  -- If this scene runs a specific event / worktable / weekly result inside mode_event, inject its ID at 0x0018548C
  if cfg.ev ~= nil then
    local target_ev = cfg.ev
    L.on_exec(EV_SCHED_PC, function()
      if ev_injected then return end
      local sp = pcsx2.get_reg("sp") & 0xffffffff
      pcsx2.write32(sp + 0x38, target_ev)
      ev_injected = true
      L.log(string.format("EV_INJECT %d (0x%x) frame %d", target_ev, target_ev, L.frame))
    end)
  end

  -- Single-string override mode (str_<EV>_<IDX>)
  if cfg.str ~= nil then
    local target_str = cfg.str
    L.on_exec(EV_MSG_SET, function()
      pcsx2.set_reg("a3", target_str)
      L.log(string.format("STR_FORCE idx=%d frame %d", target_str, L.frame))
    end)
  end

  if cfg.force_allclear then
    L.on_exec(ALLCLEAR_CHK, function()
      pcsx2.set_reg("v0", 1)
      L.log("ALLCLEAR_FORCE frame " .. L.frame)
    end)
  end

  if cfg.force_result then
    L.on_exec(RSLT_CHK, function()
      if (pcsx2.get_reg("s1") & 0xffffffff) == 0 then
        pcsx2.set_reg("s1", 1)
        L.log("RESULT_FORCE frame " .. L.frame)
      end
    end)
  end
end

if FAST then
  -- Advance typewriter immediately inside EventMsg_Step
  L.on_exec(EV_MSG_STEP, function()
    local box = pcsx2.get_reg("a1") & 0xffffffff
    if box >= 0x100000 and box < 0x2000000 then
      local sptr = rd32(box + 0x14)
      if sptr >= 0x100000 and sptr < 0x2000000 then
        local c = rd16(box + 0x1c)
        while c < 512 do
          local ch = rd16(sptr + c * 2)
          if ch == 0x8000 then break end
          c = c + 1
        end
        pcsx2.write16(box + 0x1c, c)
      end
    end
  end)
end

local function check_flag()
  if not SCENE_FLAG then return false end
  if not warped then return false end
  if SCENE_FLAG == PROC_MGR_PTR then
    return (cur_mode_desc() & 0xffff) == SCENE_VAL
  elseif SCENE_FLAG == WORKTABLE_P then
    local active = rd32(WORKTABLE_P) ~= 0
    return (SCENE_VAL ~= 0) == active
  elseif SCENE_FLAG == RESULT_P then
    local active = rd32(RESULT_P) ~= 0
    return (SCENE_VAL ~= 0) == active
  elseif SCENE_FLAG == GAMESTATE_P then
    local gs = rd32(GAMESTATE_P)
    if gs < 0x100000 or gs >= 0x2000000 then return false end
    return rd8(gs + 2) == SCENE_VAL
  elseif SCENE_VAL > 0xff then
    return rd32(SCENE_FLAG) == SCENE_VAL
  else
    return rd8(SCENE_FLAG) == SCENE_VAL
  end
end

local last_ok = nil
L.on_frame(function(n)
  apply_cheats()
  if SCENE_FLAG then
    local ok = check_flag()
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
