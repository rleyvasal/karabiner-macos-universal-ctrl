-- Exceptions: Ctrl combos that should NOT become Cmd
local exceptions = {
  {key='-', ctrl=true, shift=true},   -- cell split
  {key='up', ctrl=true, shift=true},  -- copy last msg
  {key='`', ctrl=true, shift=nil}     -- VS Code terminal
}

-- Check if current combo matches an exception
local function isException(key, flags)
  for _, exc in ipairs(exceptions) do
    if exc.key == key and 
       exc.ctrl == flags.ctrl and 
       exc.shift == flags.shift then
      return true
    end
  end
  return false
end

-- Remap Ctrl to Cmd
hs.eventtap.new({hs.eventtap.event.types.keyDown}, function(event)
  local flags = event:getFlags()
  local key = hs.keycodes.map[event:getKeyCode()]

  if flags.ctrl and not isException(key, flags) then
    event:setFlags({cmd=true, shift=flags.shift, alt=flags.alt, fn=flags.fn})
  end

  return false
end):start()

print("Hammerspoon: Ctrl→Cmd remapping loaded!")