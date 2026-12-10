-- fl26wrap -- loader for fl26wrap.dll: exit ef0's stuck loop past record 16384
-- where its third scanner loops forever on garbage bounds (see the .c).
local m = {}
function m.init(ctx)
  ffi.cdef([[
    void* fl26wr_LoadLibraryA(const char* name) asm("LoadLibraryA");
    void* fl26wr_GetProcAddress(void* module, const char* name) asm("GetProcAddress");
    typedef int (*fl26_wrap_install_t)(uint64_t base);
  ]])
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26wrap.dll"
  local dll = ffi.C.fl26wr_LoadLibraryA(path)
  if dll == nil then log("fl26wrap: could not load " .. path); return end
  local install = ffi.C.fl26wr_GetProcAddress(dll, "fl26_wrap_install")
  if install == nil then log("fl26wrap: the DLL lacks its export"); return end
  local code = ffi.cast("fl26_wrap_install_t", install)(0x140000000ULL)
  if code ~= 0 then log("fl26wrap: NOT installed (check " .. code .. ")"); return end
  log("fl26wrap: ok -- ef0 stuck loop bypassed past team record 16384")
end
return m
