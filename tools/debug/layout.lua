-- Optional marker-tour tracing. Pass alongside warp.lua, after --script.
local function reg(r) return pcsx2.get_reg(r) & 0xffffffff end
if SEED then
  L.on_exec(0x1794e0, function()
    if reg("a0") ~= 0x2e4bc0 and reg("a0") ~= 0x2e4c78 and reg("a0") ~= 0x2e4cd8 then return end
    local gs = pcsx2.read32(0x2e5080)
    for i=0,0x27 do pcsx2.write8(gs+0x1a50+i, 0xff) end
    for i=0,0x13f do pcsx2.write8(gs+0x2d0+i, 1) end
    L.log("SEED "..gs)
  end)
  L.on_exec(0x1a9d70, function()
    for n=0,3 do
      local p = pcsx2.read32(reg("s5")+4*n)
      local lines = {}
      for i=0,95 do
        local src = p+16*i
        local dst = p+0x600+10*i
        if pcsx2.read8(src+1) == 1 then
          lines[#lines+1] = string.format("%d:%08x/%08x",i,pcsx2.read32(src),pcsx2.read32(dst))
        end
      end
      L.log(string.format("WORK %d %x %s", n,p,table.concat(lines," ")))
    end
  end)
end
local function trace(pc, label)
  local seen = {}
  L.on_exec(pc, function()
    local from = reg("ra")
    if seen[from] then return end
    seen[from] = true
    L.log(string.format("%5d %-12s %08x from=%08x v0=%08x a0=%08x a1=%08x",
          L.frame, label, pc, from, reg("v0"), reg("a0"), reg("a1")))
  end)
end
for _,pc in ipairs({0x1ba298,0x1ba2c0,0x1ba300,0x1ba32c,0x1ba364,0x1ba404,
                     0x1ba734,0x206340,0x1f06b0,0x171650,0x1a78f0,0x1a7cb0}) do
  trace(pc, "layout")
end
L.on_exec(0x1794e0, function()
  L.log(string.format("MODE %x frame %d",reg("a0"),L.frame))
end)
L.on_exec(0x1aeb40, function()
  local s = ""
  local p = reg("a1")
  if p >= 0x100000 and p < 0x1ffff00 then
    for i=0,127 do
      local c = pcsx2.read8(p+i) & 0xff
      if c < 32 or c > 126 then break end
      s = s .. string.char(c)
    end
  end
  L.log(string.format("LOAD %d %x %s", L.frame,reg("ra"),s))
end)
