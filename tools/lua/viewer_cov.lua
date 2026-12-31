-- High-speed live-renderer text coverage sweep for Suzumiya Haruhi no Tomadoi (PS2).
-- Boots cold into ev110001, captures EventMsg_Draw's live box, then feeds every string
-- from PLAYLIST (lines: "<id>\t<hex_u16_le>") into the game's EventMsg_Draw renderer,
-- logging "TEXT <id>" only after EventMsg_Draw actually executes on that string.
--
-- Optional vars:
--   PLAYLIST='path/to/playlist.tsv'
--   SHOOT=1          save a screenshot for every item (for widest-string visual spot-checks)
--   HOLD_FRAMES=4    frames to wait before shooting when SHOOT=1 (default 4)

local CHANGE_MODE  = 0x001794E0
local EV_SCHED_PC  = 0x0018548C
local EV_MSG_SET   = 0x00171650
local EV_MSG_DRAW  = 0x001717B0
local MODE_BUMPER  = 0x002E4BC0
local MODE_EVENT   = 0x002E4C78
local SCRATCH_BUF  = 0x01F78000
local target_ev    = EVENT_ID or 110001

local items = {}
if not PLAYLIST then error("viewer_cov.lua: PLAYLIST required") end
for line in io.lines(PLAYLIST) do
  if line ~= "" and not line:match("^#") then
    local id, hex = line:match("^([^\t]+)\t(%x+)$")
    if id and hex then
      local bytes = hex:gsub("%x%x", function(h) return string.char(tonumber(h, 16)) end)
      if bytes:sub(-2) ~= "\x00\x80" then bytes = bytes .. "\x00\x80" end
      items[#items + 1] = { id = id, bytes = bytes }
    end
  end
end
if #items == 0 then error("viewer_cov.lua: empty PLAYLIST") end

local function rd32(a) return pcsx2.read32(a) & 0xffffffff end
local function rd16(a) return pcsx2.read16(a) & 0xffff end

local warped = false
local ev_injected = false
local msg_box = 0
local drawn_at = nil
local cur_i = 0
local rendered_cur = false
local logged_count = 0
local phase = "wait_box"
local hold_until = 0
local finished = false

L.on_exec(CHANGE_MODE, function()
  if warped then return end
  if (pcsx2.get_reg("a0") & 0xffffffff) ~= MODE_BUMPER then return end
  pcsx2.set_reg("a0", MODE_EVENT)
  warped = true
end)

L.on_exec(EV_SCHED_PC, function()
  if ev_injected then return end
  local sp = pcsx2.get_reg("sp") & 0xffffffff
  pcsx2.write32(sp + 0x38, target_ev)
  ev_injected = true
end)

local function load_item(it)
  local b = it.bytes
  if #b < 2 or b:byte(#b - 1) ~= 0x00 or b:byte(#b) ~= 0x80 then
    b = b .. "\x00\x80"
  end
  pcsx2.write_bytes(SCRATCH_BUF, b)
  local len = (#b // 2) - 1
  if len > 511 then len = 511 end
  pcsx2.write32(msg_box + 0x14, SCRATCH_BUF)
  pcsx2.write16(msg_box + 0x0a, 1)
  pcsx2.write16(msg_box + 0x0c, 1)
  pcsx2.write16(msg_box + 0x1c, len)
  pcsx2.write16(msg_box + 0x1e, 0)
  pcsx2.write32(msg_box + 0x20, 1)
  rendered_cur = false
end

L.on_exec(EV_MSG_SET, function()
  if msg_box == 0 then
    msg_box = pcsx2.get_reg("a2") & 0xffffffff
    phase = "wait_draw"
  end
end)

L.on_exec(EV_MSG_DRAW, function()
  local box = pcsx2.get_reg("a1") & 0xffffffff
  if box ~= msg_box then return end
  if phase == "wait_draw" and drawn_at == nil then
    if rd32(box + 0x20) ~= 0 and rd16(box + 0x1c) > 0 then
      drawn_at = L.frame + (WARMUP_FRAMES or 45)
    end
  elseif phase == "run" and cur_i >= 1 and cur_i <= #items and not rendered_cur then
    if rd32(box + 0x14) == SCRATCH_BUF then
      rendered_cur = true
      logged_count = logged_count + 1
      L.log("TEXT " .. items[cur_i].id)
    end
  end
end)

L.on_frame(function(n)
  if finished then return end
  if phase == "wait_box" then
    if warped and n % 50 == 0 then L.press("circle", 6) end
    return
  end
  if phase == "wait_draw" then
    if drawn_at and n >= drawn_at then
      phase = "run"
      cur_i = 1
      load_item(items[cur_i])
      hold_until = n + (HOLD_FRAMES or 4)
    end
    return
  end
  if phase == "run" then
    if not rendered_cur then return end
    if SHOOT then
      if n < hold_until then return end
      local shot_name = string.format("w%03d_%s", cur_i, items[cur_i].id:gsub("[^%w_-]", "_"))
      L.shot(shot_name)
    end
    cur_i = cur_i + 1
    if cur_i > #items then
      finished = true
      L.log(string.format("VIEWER_COV_DONE %d/%d frame=%d", logged_count, #items, n))
      L.stop()
      return
    end
    load_item(items[cur_i])
    hold_until = n + (HOLD_FRAMES or 4)
  end
end)
