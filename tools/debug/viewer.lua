-- String viewer for Suzumiya Haruhi no Tomadoi (PS2, SLPS-25822).
-- Boots cold into an event dialogue box (ev000010 by default, or any EVENT_ID) and cycles through
-- arbitrary string indices (or custom u16 glyph hex streams) in the game's real EventMsg box,
-- logging "TEXT <id>" for textcover.py and shooting each fully-typed line.
--
-- Usage:
--   1) Show a list of string indices from an event file:
--      emu.py ISO --out work/qa/view --script tools/debug/viewer.lua \
--        --var "EVENT_ID=10" --var "IDS='0,1,2,3,4'" --frames 3000
--   2) Show arbitrary u16 strings from a playlist file (lines: "id<TAB>hex_u16_le", terminated with 0080):
--      emu.py ISO --out work/qa/view --script tools/debug/viewer.lua \
--        --var "PLAYLIST=[[abs/path/to/playlist.tsv]]" --frames 5000

local CHANGE_MODE  = 0x001794E0
local EV_SCHED_PC  = 0x0018548C
local EV_MSG_SET   = 0x00171650  -- EventMsg_SetString(this, tbl, box, str_idx)
local EV_MSG_DRAW  = 0x001717B0  -- EventMsg_Draw(this, box)
local MODE_BUMPER  = 0x002E4BC0
local MODE_EVENT   = 0x002E4C78

-- Safe scratch buffer in EE RAM (top of 32 MB stack is 0x01F80000..0x02000000; 0x01F78000 is unused high heap)
local SCRATCH_BUF  = 0x01F78000
local target_ev    = EVENT_ID or 110001

local items = {}
if PLAYLIST then
  for line in io.lines(PLAYLIST) do
    if line ~= "" and not line:match("^#") then
      local id, hex = line:match("^([^\t]+)\t(%x+)$")
      if id and hex then
        local bytes = hex:gsub("%x%x", function(h) return string.char(tonumber(h, 16)) end)
        items[#items + 1] = { id = id, bytes = bytes }
      end
    end
  end
elseif IDS then
  for tok in tostring(IDS):gmatch("[^,%s]+") do
    local idx = tonumber(tok)
    if idx then
      items[#items + 1] = { id = string.format("ev%06d:%d", target_ev, idx), idx = idx }
    end
  end
else
  for i = 0, 4 do
    items[#items + 1] = { id = string.format("ev%06d:%d", target_ev, i), idx = i }
  end
end

if #items == 0 then error("viewer.lua: empty item list") end

local function rd32(a) return pcsx2.read32(a) & 0xffffffff end
local function rd16(a) return pcsx2.read16(a) & 0xffff end

local warped = false
local ev_injected = false
local msg_box = 0
local msg_tbl = 0
local drawn_at = nil
local cur_i = 0
local phase = "wait_box"  -- wait_box -> wait_draw -> load -> settle -> done
local settle_until = 0
local finished = false

L.on_exec(CHANGE_MODE, function()
  if warped then return end
  local a0 = pcsx2.get_reg("a0") & 0xffffffff
  if a0 ~= MODE_BUMPER then return end
  pcsx2.set_reg("a0", MODE_EVENT)
  warped = true
  L.log(string.format("VIEWER_WARP ev=%d items=%d frame=%d", target_ev, #items, L.frame))
end)

L.on_exec(EV_SCHED_PC, function()
  if ev_injected then return end
  local sp = pcsx2.get_reg("sp") & 0xffffffff
  pcsx2.write32(sp + 0x38, target_ev)
  ev_injected = true
end)

local function load_item(it)
  local ptr
  if it.bytes then
    pcsx2.write_bytes(SCRATCH_BUF, it.bytes .. "\x00\x80")
    ptr = SCRATCH_BUF
  else
    local offs = rd32(msg_tbl + 4)
    local blob = rd32(msg_tbl + 8)
    local byte_off = rd32(offs + it.idx * 4) & 0xfffffffe
    ptr = blob + byte_off
  end
  -- Count u16 length up to 0x8000 terminator so we display the whole string cleanly
  local len = 0
  while len < 512 do
    if rd16(ptr + len * 2) == 0x8000 then break end
    len = len + 1
  end
  pcsx2.write32(msg_box + 0x14, ptr)
  pcsx2.write16(msg_box + 0x0a, 1)    -- state = typing -> next EventMsg_Step finishes cleanly to state 2
  pcsx2.write16(msg_box + 0x0c, 1)    -- active = 1
  pcsx2.write16(msg_box + 0x1c, len)  -- show all glyphs immediately
  pcsx2.write16(msg_box + 0x1e, 0)
  pcsx2.write32(msg_box + 0x20, 1)
  L.log(string.format("TEXT %s", it.id))
end

-- Capture the live msg_box and text_table on the first dialogue line of the event!
L.on_exec(EV_MSG_SET, function()
  if msg_box == 0 then
    msg_tbl = pcsx2.get_reg("a1") & 0xffffffff
    msg_box = pcsx2.get_reg("a2") & 0xffffffff
    L.log(string.format("VIEWER_CAPTURED tbl=0x%08x box=0x%08x frame=%d", msg_tbl, msg_box, L.frame))
    phase = "wait_draw"
  end
end)

-- Wait until EventMsg_Draw actually draws the live box so any fade-in/open animation is running
L.on_exec(EV_MSG_DRAW, function()
  if phase == "wait_draw" and drawn_at == nil then
    local box = pcsx2.get_reg("a1") & 0xffffffff
    if box == msg_box and rd32(box + 0x20) ~= 0 and rd16(box + 0x1c) > 0 then
      drawn_at = L.frame + (WARMUP_FRAMES or 50)
      L.log(string.format("VIEWER_DRAW_LIVE box=0x%08x frame=%d start=%d", box, L.frame, drawn_at))
    end
  end
end)

L.on_frame(function(n)
  if finished then return end
  if phase == "wait_box" then
    -- Advance intro/fade/floating text until the first op 0x00 dialogue box opens
    if warped and n % 60 == 0 then
      L.press("circle", 6)
    end
    return
  end

  if phase == "wait_draw" then
    if drawn_at and n >= drawn_at then
      phase = "load"
    end
    return
  end

  if phase == "load" then
    cur_i = cur_i + 1
    if cur_i > #items then
      finished = true
      L.log(string.format("VIEWER_DONE %d frame=%d", #items, n))
      L.stop()
      return
    end
    load_item(items[cur_i])
    settle_until = n + (HOLD_FRAMES or 12)
    phase = "settle"
  elseif phase == "settle" then
    if n >= settle_until then
      local shot_name = string.format("v%04d_%s", cur_i, items[cur_i].id:gsub("[^%w_-]", "_"))
      L.shot(shot_name)
      L.log(string.format("VIEWER_SHOT %s id=%s frame=%d", shot_name, items[cur_i].id, n))
      phase = "load"
    end
  end
end)
