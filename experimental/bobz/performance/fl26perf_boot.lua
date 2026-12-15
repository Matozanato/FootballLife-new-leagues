local m = {}

local function load_dll(path)
    local n = ffi.C.fl26perf_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
    if n > 0 then
        local w = ffi.new("uint16_t[?]", n)
        ffi.C.fl26perf_MultiByteToWideChar(65001, 0, path, -1, w, n)
        local h = ffi.C.fl26perf_LoadLibraryW(w)
        if h ~= nil then return h end
    end
    return ffi.C.fl26perf_LoadLibraryA(path)
end

local function heap_safe_write()
    -- memory.safe_search existe so se a memlib carregou o cdef de MEMORY_BASIC_INFORMATION/VirtualQuery
    if type(memory) ~= "table" or type(memory.write) ~= "function" or type(memory.safe_search) ~= "function" then
        return "sem memory.write/memlib"
    end
    if memory.fl26_heap_safe then return "ja ativo" end
    local C, orig = ffi.C, memory.write
    local mbi = ffi.new("MEMORY_BASIC_INFORMATION[1]")
    local size = ffi.sizeof(mbi)
    memory.write = function(addr, s)
        local len = #s
        local a = tonumber(ffi.cast("uint64_t", ffi.cast("char*", addr)))
        local last, page = a + len - 1, a - a % 4096
        while page <= last do
            if tonumber(C.VirtualQuery(ffi.cast("void*", page), mbi, size)) == 0
                or mbi[0].Protect ~= 0x04 or mbi[0].Type ~= 0x20000 then
                return orig(addr, s)
            end
            page = tonumber(ffi.cast("uint64_t", mbi[0].BaseAddress)) + tonumber(mbi[0].RegionSize)
        end
        ffi.copy(ffi.cast("char*", addr), s, len)
    end
    memory.fl26_heap_safe = true
    return "ativo"
end

local function anchor_handlers(ctx)
    if ctx._fl26_handlers then return "ja ativo" end
    local held, register = {}, ctx.register
    ctx._fl26_handlers = held
    ctx.register = function(event, handler)
        if type(handler) == "function" then held[handler] = true end
        return register(event, handler)
    end
    return "ativo"
end

function m.init(ctx)
    log("fl26perf_boot: ctx.register anchored: " .. anchor_handlers(ctx))
    if ffi == nil then
        log("fl26perf_boot: ffi unavailable (set luajit.ext.enabled = 1)")
        return
    end
    log("fl26perf_boot: memory.write heap-safe: " .. heap_safe_write())  -- sem pcall: o sandbox do Sider nao o expoe
    ffi.cdef([[
        void* fl26perf_LoadLibraryA(const char*) __asm__("LoadLibraryA");
        void* fl26perf_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
        void* fl26perf_GetModuleHandleA(const char*) __asm__("GetModuleHandleA");
        void* fl26perf_GetProcAddress(void*, const char*) __asm__("GetProcAddress");
        int   fl26perf_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
        typedef int (*fl26perf_boot_t)(uint64_t, uint64_t, uint32_t, const char*);
        typedef int (*fl26perf_game_t)(uint64_t, uint32_t);
        typedef int (*fl26perf_apply_caps_t)(const char*);
        typedef int (*fl26perf_stats_t)(char*, int);
    ]])
    local sep = string.char(92)
    local mod_dir = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules"
    local dll = load_dll(mod_dir .. sep .. "fl26perf.dll")
    if dll == nil then
        log("fl26perf_boot: failed to load fl26perf.dll")
        return
    end
    ctx._fl26perf_dll = dll
    ctx._fl26perf_mod_dir = mod_dir
    local sider_h = ffi.C.fl26perf_GetModuleHandleA("sider.dll")
    local exe_h   = ffi.C.fl26perf_GetModuleHandleA(nil)
    local fn = ffi.C.fl26perf_GetProcAddress(dll, "fl26perf_boot")
    if sider_h ~= nil and exe_h ~= nil and fn ~= nil then
        local n = tonumber(ffi.cast("fl26perf_boot_t", fn)(
            ffi.cast("uint64_t", sider_h),
            ffi.cast("uint64_t", exe_h),
            0xFFFFFFFF,
            mod_dir))
        log(string.format("fl26perf_boot: active (%d boot optimizations installed)", n))
    end
end

return m
