-- fl26watch -- diagnostic only: writes SiderAddons\fl26watch.log with where the game's busiest
-- threads are executing, to find a freeze. Remove its line from sider.ini when done.
local m = {}

function m.init(ctx)
  ffi.cdef([[
    void* fl26wt_LoadLibraryA(const char* name) asm("LoadLibraryA");
    void* fl26wt_GetProcAddress(void* module, const char* name) asm("GetProcAddress");
    typedef int (*fl26_watch_start_t)(const char* path);
  ]])
  local sep = string.char(92)
  local dir = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "")
  local dll = ffi.C.fl26wt_LoadLibraryA(dir .. sep .. "modules" .. sep .. "fl26watch.dll")
  if dll == nil then
    log("fl26watch: could not load the DLL")
    return
  end
  local proc = ffi.C.fl26wt_GetProcAddress(dll, "fl26_watch_start")
  if proc == nil then
    log("fl26watch: the DLL has no fl26_watch_start")
    return
  end
  local code = ffi.cast("fl26_watch_start_t", proc)(dir .. sep .. "fl26watch.log")
  log("fl26watch: " .. (code == 0 and "ok" or ("failed " .. code)))
end

return m
