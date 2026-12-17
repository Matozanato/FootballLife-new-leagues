-- Read-only probes of the Cup mode draw and start (tools/native/fl26cupdiag.c); log in modules/fl26cupdiag.log.
local m = {}

function m.init(ctx)
  if not ffi then log("fl26cupdiag: requires luajit.ext.enabled = 1"); return end
  ffi.cdef([[
    void* fl26cd_LoadLibraryA(const char*) __asm__("LoadLibraryA");
    void* fl26cd_GetProcAddress(void*, const char*) __asm__("GetProcAddress");
    typedef int (*fl26cd_install_fn)(const char*);
  ]])
  local sep = string.char(92)
  local dir = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep
  local handle = ffi.C.fl26cd_LoadLibraryA(dir .. "fl26cupdiag.dll")
  if handle == nil then log("fl26cupdiag: cannot load fl26cupdiag.dll"); return end
  local install = ffi.C.fl26cd_GetProcAddress(handle, "fl26_cupdiag_install")
  if install == nil then log("fl26cupdiag: fl26_cupdiag_install missing"); return end
  log("fl26cupdiag: status=" .. tostring(ffi.cast("fl26cd_install_fn", install)(dir)))
end

return m
