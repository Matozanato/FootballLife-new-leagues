local m = { version = "1.0" }
local dll_log, dll_stats, logbuf, statbuf
local ticks = 0

local function drain(reason)
  if not dll_log then return end
  local n = tonumber(dll_log(logbuf, 8192))
  if n > 0 then
    for line in ffi.string(logbuf, n):gmatch("[^\n]+") do log(line) end
  end
  if reason then
    dll_stats(statbuf)
    log(string.format("fl27anotela: %s -- textos %d (com ano deslocado %d), inteiros %d (deslocados %d)", reason,
                      tonumber(statbuf[0]), tonumber(statbuf[1]), tonumber(statbuf[2]), tonumber(statbuf[3])))
  end
end

function m.make_key(ctx, filename)
  ticks = ticks + 1
  if ticks % 64 == 0 then drain(nil) end
  return nil
end

function m.key_down(ctx, vkey)
  if vkey == 0x79 then drain("F10") end
end

function m.init(ctx)
  if ffi == nil then log("fl27anotela: global ffi is nil -- set luajit.ext.enabled = 1"); return end
  ffi.cdef([[
    void* fl27anotela_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
    int   fl27anotela_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
    void* fl27anotela_GetProcAddress(void*, const char*) __asm__("GetProcAddress");
    void* fl27anotela_GetModuleHandleA(const char*) __asm__("GetModuleHandleA");
    unsigned long fl27anotela_GetLastError(void) __asm__("GetLastError");
  ]])
  local sep = string.char(92)
  local dir = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep
  local path = dir .. "fl27anotela.dll"
  local n = ffi.C.fl27anotela_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
  local h = nil
  if n > 0 then
    local w = ffi.new("uint16_t[?]", n)
    ffi.C.fl27anotela_MultiByteToWideChar(65001, 0, path, -1, w, n)
    h = ffi.C.fl27anotela_LoadLibraryW(w)
  end
  if h == nil then
    log(string.format("fl27anotela: LoadLibraryW falhou (err %d) -- ano interno na tela", tonumber(ffi.C.fl27anotela_GetLastError()))); return
  end
  local pi = ffi.C.fl27anotela_GetProcAddress(h, "fl27_anotela_install")
  local pl = ffi.C.fl27anotela_GetProcAddress(h, "fl27_anotela_log")
  local ps = ffi.C.fl27anotela_GetProcAddress(h, "fl27_anotela_stats")
  if pi == nil or pl == nil or ps == nil then log("fl27anotela: GetProcAddress falhou -- ano interno na tela"); return end
  dll_log = ffi.cast("int (*)(char*, int)", pl)
  dll_stats = ffi.cast("void (*)(int64_t*)", ps)
  logbuf, statbuf = ffi.new("char[8192]"), ffi.new("int64_t[4]")
  local base = ffi.cast("uint64_t", ffi.C.fl27anotela_GetModuleHandleA(nil))
  local st = tonumber(ffi.cast("int (*)(uint64_t, const char*)", pi)(base, dir .. "fl27anotela.txt"))
  drain(nil)
  local why = { [0] = "ligado", "ativo=0, desligado", "skipped: bytes do exe divergem", "memória", "tabela ausente" }
  log("fl27anotela: install = " .. st .. " (" .. (why[st] or "?") .. ")")
  ctx.register("key_down", m.key_down)
  ctx.register("livecpk_make_key", m.make_key)
end

return m
