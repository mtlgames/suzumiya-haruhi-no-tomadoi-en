-- Marker-only routes. Exercise the game's renderers with populated records.
local function reg(r) return pcsx2.get_reg(r) & 0xffffffff end
if ROLL then
  L.on_exec(0x266e64, function()
    pcsx2.set_reg("v1",7)
    L.log("LSLG credits at "..L.frame)
  end)
end
if NARRATE then
  L.on_exec(0x171650,function()
    L.log(string.format("Set %d at %d",reg("a3"),L.frame))
  end)
end
if RESULT then
  L.on_exec(0x1fc914, function()
    local base = reg("s3") + 0x11215
    pcsx2.write8(base,1)
    pcsx2.write8(base+1,15)
    pcsx2.set_reg("v0",1)
    L.log("Result tasks at "..base)
  end)
end
if LOVE then
  -- Substitute a profile or meeting-place command at the next script step.
  local fired = false
  L.on_exec(0x262f34, function()
    if fired then return end
    L.log(string.format("Op %x at %d",reg("v0"),L.frame))
    if L.frame < (AT or 10) then return end
    fired = true
    L.log(string.format("Command %x -> %x at %d", reg("v0"),LOVE,L.frame))
    pcsx2.set_reg("v0",LOVE)
  end)
  L.on_exec(0x25e544, function() pcsx2.set_reg("s0",1) end)
  L.on_exec(0x25e654, function() pcsx2.set_reg("s0",1) end)
end
if BOARD then
  local fired = false
  L.on_exec(0x18b624, function()
    local base = reg("s2")
    local mode = pcsx2.read8(base+0x2e8)
    if fired then return end
    if BOARD==1 then
      if mode==23 then pcsx2.write8(base+0x300,2) end
      return
    end
    if L.frame < (AT or 1350) then return end
    fired = true
    L.log(string.format("Board %d cursor %d at %d",mode,reg("s0"),L.frame))
    -- Open the active week’s third square, then enter its event list.
    pcsx2.write8(base+0x2e8,25)
    pcsx2.write8(base+0x2f8,22)
    pcsx2.write8(base+0x2f9,0)
    pcsx2.write8(base+0x2fa,1)
    pcsx2.set_reg("s0",2)
  end)
  L.on_exec(0x2ae540,function() pcsx2.set_reg("v1",1) end)
  for _,pc in ipairs({0x195670,0x198624,0x198720,0x2ae748,0x193aac}) do
    local once = false
    L.on_exec(pc,function()
      if once then return end
      once = true
      L.log(string.format("Board %x %d %x %x",pc,L.frame,reg("a1"),reg("a2")))
    end)
  end
end
