--[[
fl26wm -- loader for fl26wm.dll: the FL 2027 watermark on its own (24.11.2026).

It only draws. Nothing of the game or of the world depends on it and it switches nothing off;
in FL26 it does nothing. See tools/native/fl26wm.c.

Requires sider.ini: luajit.ext.enabled = 1 (global ffi).
--]]

local m = {}
local tick, logfn
local buf
local frames = 0

-- B294: LoadLibraryW, so a game folder with any name loads the DLL (as fl26walk does)
local function load_dll(path)
  local n = ffi.C.fl26wm_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
  if n > 0 then
    local w = ffi.new("uint16_t[?]", n)
    ffi.C.fl26wm_MultiByteToWideChar(65001, 0, path, -1, w, n)
    local h = ffi.C.fl26wm_LoadLibraryW(w)
    if h ~= nil then return h end
  end
  return ffi.C.LoadLibraryA(path)
end

local function drain()
  if not logfn then return end
  if tick then tick() end
  logfn(buf, 4096)
  for line in ffi.string(buf):gmatch("[^\n]+") do log(line) end
end

function m.display_frame(ctx)
  frames = frames + 1
  if frames % 120 == 0 then drain() end
end

function m.init(ctx)
  if ffi == nil then log("fl26wm: global ffi is nil -- set luajit.ext.enabled = 1"); return end
  ffi.cdef([[
    void*    LoadLibraryA(const char*);
    void*    fl26wm_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
    int      fl26wm_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
    void*    GetProcAddress(void*, const char*);
    void*    GetModuleHandleA(const char*);
    unsigned long GetLastError(void);
    typedef int  (*fl26_wm_install_t)(uint64_t);
    typedef int  (*fl26_wm_log_t)(char*, int);
    typedef void (*fl26_wm_tick_t)(void);
  ]])
  local sep = string.char(92)
  local dllpath = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26wm.dll"
  local h = load_dll(dllpath)
  if h == nil then
    log(string.format("fl26wm: LoadLibrary failed (err %d): %s", tonumber(ffi.C.GetLastError()), dllpath)); return
  end
  local pi = ffi.C.GetProcAddress(h, "fl26_wm_install")
  local pl = ffi.C.GetProcAddress(h, "fl26_wm_log")
  local pt = ffi.C.GetProcAddress(h, "fl26_wm_tick")
  if pi == nil or pl == nil or pt == nil then log("fl26wm: GetProcAddress failed"); return end
  logfn = ffi.cast("fl26_wm_log_t", pl)
  tick = ffi.cast("fl26_wm_tick_t", pt)
  buf = ffi.new("char[4096]")
  local base = ffi.cast("uint64_t", ffi.C.GetModuleHandleA(nil))
  local status = tonumber(ffi.cast("fl26_wm_install_t", pi)(base))
  drain()
  if status == 1 then return end                 -- FL26: nothing to do
  ctx.register("display_frame", m.display_frame)
end

return m
