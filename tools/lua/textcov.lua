-- Lightweight runtime text coverage hook for Haruhi PS2 QA tours.
-- Loads BYTES_MAP (work/qa/cover/bytes_map.lua: hex_u16_le -> {id1, ...}) and logs
-- "TEXT <hex_id>" whenever the live game displays a matched string via EventMsg, FontObj, or WTFont.

local MAP_PATH = BYTES_MAP or "work/qa/cover/bytes_map.lua"
local map_fn, err = loadfile(MAP_PATH)
if not map_fn then
  L.log("TEXTCOV_WARN cannot load " .. tostring(MAP_PATH) .. ": " .. tostring(err))
  return
end
local BYTES_TO_IDS = map_fn()

local function rd32(a) return pcsx2.read32(a) & 0xffffffff end
local function rd16(a) return pcsx2.read16(a) & 0xffff end

local seen_ptrs = {}
local seen_ids = {}

local function check_u16_ptr(ptr)
  if ptr < 0x100000 or ptr >= 0x1ffff00 then return end
  if seen_ptrs[ptr] then return end
  seen_ptrs[ptr] = true
  local parts = {}
  for i = 0, 511 do
    local code = rd16(ptr + i * 2)
    if code == 0x8000 then break end
    parts[#parts + 1] = string.format("%02x%02x", code & 0xff, (code >> 8) & 0xff)
  end
  if #parts == 0 then return end
  local key = table.concat(parts)
  local ids = BYTES_TO_IDS[key]
  if ids then
    for _, idx in ipairs(ids) do
      if not seen_ids[idx] then
        seen_ids[idx] = true
        L.log(string.format("TEXT %05x", idx))
      end
    end
  end
end

-- 1) EventMsg_SetString(this, tbl, box, str_idx)
L.on_exec(0x00171650, function()
  local tbl = pcsx2.get_reg("a1") & 0xffffffff
  local idx = pcsx2.get_reg("a3") & 0xffffffff
  if tbl < 0x100000 or tbl >= 0x1ffff00 or idx > 10000 then return end
  local offs = rd32(tbl + 4)
  local blob = rd32(tbl + 8)
  if offs < 0x100000 or blob < 0x100000 then return end
  local byte_off = rd32(offs + idx * 4) & 0xfffffffe
  check_u16_ptr(blob + byte_off)
end)

-- 2) EventMsg_Draw(this, box) -- catches choice/bubble/narration boxes too
L.on_exec(0x001717B0, function()
  local box = pcsx2.get_reg("a1") & 0xffffffff
  if box < 0x100000 or box >= 0x1ffff00 then return end
  if rd32(box + 0x20) == 0 then return end
  check_u16_ptr(rd32(box + 0x14))
end)

-- 3) FontObj per-glyph hook (0x001A6358): check string only at glyph index 0 (s4 == 0)
L.on_exec(0x001A6358, function()
  if (pcsx2.get_reg("s4") & 0xffffffff) ~= 0 then return end
  local s5 = pcsx2.get_reg("s5") & 0xffffffff
  if s5 < 0x100000 or s5 >= 0x1ffff00 then return end
  check_u16_ptr(rd32(s5 + 8))
end)

-- 4) WTFont_BuildSprites(this, out_sprites, text_u16, flag, max_count)
L.on_exec(0x001A78F0, function()
  check_u16_ptr(pcsx2.get_reg("a2") & 0xffffffff)
end)

-- 5) Text table length loader (0x001D5640, a1 = u16 string)
L.on_exec(0x001D5640, function()
  check_u16_ptr(pcsx2.get_reg("a1") & 0xffffffff)
end)
