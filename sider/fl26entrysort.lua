-- fl26entrysort -- loader for fl26entrysort.dll: with competition ids past 1023 the clubs of
-- different competitions mixed in Select Team (youth sides inside the classics leagues).
-- See tools/native/fl26entrysort.c. Load it right after fl26caps.lua.
local m = {}

function m.init(ctx)
  ffi.cdef([[
    void* fl26es_LoadLibraryA(const char* name) asm("LoadLibraryA");
    void* fl26es_GetProcAddress(void* module, const char* name) asm("GetProcAddress");
    typedef int (*fl26_entrysort_install_t)(uint64_t base);
  ]])
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26entrysort.dll"
  local dll = ffi.C.fl26es_LoadLibraryA(path)
  if dll == nil then
    log("fl26entrysort: could not load " .. path)
    return
  end
  local proc = ffi.C.fl26es_GetProcAddress(dll, "fl26_entrysort_install")
  if proc == nil then
    log("fl26entrysort: the DLL has no fl26_entrysort_install")
    return
  end
  local code = ffi.cast("fl26_entrysort_install_t", proc)(0x140000000ULL)
  if code == 0 then
    log("fl26entrysort: ok -- competition entries and regulations sorted by the whole id")
  else
    log("fl26entrysort: NOT installed (check " .. code .. ")")
  end
end

return m
