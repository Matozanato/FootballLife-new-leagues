-- fl26perf.lua -- Engine & Master League native optimizer (place AFTER fl26seasonend.lua!)
-- Dynamically reads live EditBlock layout after fl26caps/ModStudio and installs O(1) engine hooks.
local m = {}

local function ensure_cdef()
    if m._cdef then return end
    ffi.cdef([[
        void* fl26perf_g_LoadLibraryA(const char*) __asm__("LoadLibraryA");
        void* fl26perf_g_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
        void* fl26perf_g_GetModuleHandleA(const char*) __asm__("GetModuleHandleA");
        void* fl26perf_g_GetProcAddress(void*, const char*) __asm__("GetProcAddress");
        int   fl26perf_g_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
        typedef int (*fl26perf_g_game_t)(uint64_t, uint32_t);
        typedef void (*fl26perf_g_match_t)(int);
    ]])
    m._cdef = true
end

function m.init(ctx)
    if ffi == nil then
        log("fl26perf: ffi unavailable (set luajit.ext.enabled = 1)")
        return
    end
    ensure_cdef()
    local sep = string.char(92)
    local mod_dir = ctx._fl26perf_mod_dir or (ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules")
    local dll = ctx._fl26perf_dll
    if dll == nil then
        local path = mod_dir .. sep .. "fl26perf.dll"
        local n = ffi.C.fl26perf_g_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
        if n > 0 then
            local w = ffi.new("uint16_t[?]", n)
            ffi.C.fl26perf_g_MultiByteToWideChar(65001, 0, path, -1, w, n)
            dll = ffi.C.fl26perf_g_LoadLibraryW(w)
        end
        if dll == nil then dll = ffi.C.fl26perf_g_LoadLibraryA(path) end
        if dll == nil then log("fl26perf: failed to load fl26perf.dll"); return end
    end
    local exe_h = ffi.C.fl26perf_g_GetModuleHandleA(nil)
    local fn = ffi.C.fl26perf_g_GetProcAddress(dll, "fl26perf_game")
    if exe_h ~= nil and fn ~= nil then
        local ok = tonumber(ffi.cast("fl26perf_g_game_t", fn)(ffi.cast("uint64_t", exe_h), 0xFFFFFFFF))
        log(string.format("fl26perf: active (%d engine optimizations installed)", ok))
    end
    -- PERF-04 (bit 24): the 60 fps cap of the frame function applies outside matches only
    local sm = ffi.C.fl26perf_g_GetProcAddress(dll, "fl26perf_set_match")
    if sm ~= nil then
        m._set_match = ffi.cast("fl26perf_g_match_t", sm)
        ctx.register("set_teams", m.set_teams)
        ctx.register("context_reset", m.context_reset)
    end
end

function m.set_teams(ctx, home, away)
    if m._set_match then m._set_match(1) end
end

function m.context_reset(ctx)
    if m._set_match then m._set_match(0) end
end

return m
