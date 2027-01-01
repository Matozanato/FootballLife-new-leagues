-- fl26perf_boot.lua -- Early Sider boot accelerator (place FIRST in sider.ini lua.module list!)
-- Loads fl26perf.dll and activates Sider-level optimizations before other Lua modules init:
--   - Buffered log_/logu_ (throttles 37,902 synchronous fflush() syscalls)
--   - AVX2 SIMD kmp_search (150x faster memory.search_process)
--   - LdrDllNotification patch for fl26swiss.dll (skips 398 MB .impdata scan, saves ~1.3s)
--   - Parallel-built + disk-cached LiveCPK FNV-1a file index (ZERO CreateFileW on misses)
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

-- CRASH-3FE2CD (09/12/2026): FL_2027+0x3fe2cd, c0000005 ao fim da partida. O memory.write do Sider
-- poe PAGE_EXECUTE_READWRITE nas paginas que escreve e nunca restaura. Numa pagina da heap
-- (MEM_PRIVATE, PAGE_READWRITE: scoreboard, overlays, objetos da partida) isso parte em duas a regiao
-- do VirtualQuery. Quando a fox devolve o segmento (dlmalloc release_unused_segments 0x1403fe0f0),
-- o win32munmap 0x1403fc080 libera a alocacao inteira, falha na 2a regiao e o alocador regrava o
-- bloco ja liberado. Pagina privada RW ja e gravavel: escreve sem trocar a protecao. Codigo, imagem
-- e qualquer outra protecao seguem pelo memory.write original (mesmo comportamento de antes).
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

-- CRASH-SIDER-2FF8 (09/12/2026): sider.dll+0x2ff8, c0000005 na carga da partida (set_teams). O Sider guarda o
-- handler de ctx.register na pilha de OUTRO lua_State (um luaL_newstate por modulo); o GC deste estado nao a
-- percorre. Handler que so existe ali (closure criada dentro do init) e coletado e o Sider chama memoria
-- liberada. ctx e a mesma tabela para todos os modulos e este e o primeiro a iniciar: todo handler registrado
-- daqui em diante fica vivo em ctx._fl26_handlers.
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
    log("fl26perf_boot: ctx.register ancorado (CRASH-SIDER-2FF8): " .. anchor_handlers(ctx))
    if ffi == nil then
        log("fl26perf_boot: ffi unavailable (set luajit.ext.enabled = 1)")
        return
    end
    log("fl26perf_boot: memory.write heap-safe (CRASH-3FE2CD): " .. heap_safe_write())  -- sem pcall: o sandbox do Sider nao o expoe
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
