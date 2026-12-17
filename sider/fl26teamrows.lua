-- fl26teamrows -- loader for fl26teamrows.dll: more than 16384 clubs.
-- A career numbers the rows of its team array in 14 bits; the DLL makes the game's three club
-- lookups look 16384 records further on. See tools/native/fl26teamrows.c.
-- Load it after fl26caps.lua (it reads the offsets that set has moved).
local m = {}

function m.init(ctx)
  ffi.cdef([[
    void* fl26tr_LoadLibraryA(const char* name) asm("LoadLibraryA");
    void* fl26tr_GetProcAddress(void* module, const char* name) asm("GetProcAddress");
    typedef int (*fl26_teamrows_install_t)(uint64_t base);
    typedef void (*fl26_teamrows_layout_t)(uint32_t* out);
  ]])
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26teamrows.dll"
  local dll = ffi.C.fl26tr_LoadLibraryA(path)
  if dll == nil then
    log("fl26teamrows: could not load " .. path)
    return
  end
  local install = ffi.C.fl26tr_GetProcAddress(dll, "fl26_teamrows_install")
  local layout = ffi.C.fl26tr_GetProcAddress(dll, "fl26_teamrows_layout")
  if install == nil or layout == nil then
    log("fl26teamrows: the DLL lacks its exports")
    return
  end
  local code = ffi.cast("fl26_teamrows_install_t", install)(0x140000000ULL)
  if code ~= 0 then
    log("fl26teamrows: NOT installed (check " .. code .. ")")
    return
  end
  local v = ffi.new("uint32_t[4]")
  ffi.cast("fl26_teamrows_layout_t", layout)(v)
  log(string.format("fl26teamrows: ok -- team array +0x%x, count +0x%x, mode +0x%x, cap %d",
                    v[0], v[1], v[2], v[3]))
end

return m
