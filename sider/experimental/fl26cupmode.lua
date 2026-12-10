-- Makes the cups listed in modules/fl26cupmode.txt playable in Cup mode (tools/native/fl26cupmode.c).
local m = {}

function m.init(ctx)
  if not ffi then log("fl26cupmode: requires luajit.ext.enabled = 1"); return end
  ffi.cdef([[
    void* fl26cm_LoadLibraryA(const char*) __asm__("LoadLibraryA");
    void* fl26cm_GetProcAddress(void*, const char*) __asm__("GetProcAddress");
    typedef int (*fl26cm_install_fn)(const char*);
  ]])
  local sep = string.char(92)
  local dir = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep
  local handle = ffi.C.fl26cm_LoadLibraryA(dir .. "fl26cupmode.dll")
  if handle == nil then log("fl26cupmode: cannot load fl26cupmode.dll"); return end
  local install = ffi.C.fl26cm_GetProcAddress(handle, "fl26_cupmode_install")
  if install == nil then log("fl26cupmode: fl26_cupmode_install missing"); return end
  local status = ffi.cast("fl26cm_install_fn", install)(dir)
  log("fl26cupmode: status=" .. tostring(status) .. " (see modules/fl26cupmode.log)")
end

return m
