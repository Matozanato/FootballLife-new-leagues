-- fl26caps_fast.lua -- Native <10ms C applier for the user's own fl26caps.lua (with Sider-sandbox fallback)
-- Zero pcall/dofile calls (100% compatible with Sider 7.3.3 sandbox); works even without fl26perf_boot.lua.
local m = {}

local function ensure_cdef()
    if m._cdef or ffi == nil then return end
    ffi.cdef([[
        void* fl26capsf_LoadLibraryA(const char*) __asm__("LoadLibraryA");
        void* fl26capsf_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
        void* fl26capsf_GetProcAddress(void*, const char*) __asm__("GetProcAddress");
        void* fl26capsf_VirtualAlloc(void*, size_t, uint32_t, uint32_t) __asm__("VirtualAlloc");
        int   fl26capsf_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
        int   fl26capsf_WideCharToMultiByte(unsigned int, unsigned long, const uint16_t*, int, char*, int, const char*, int*) __asm__("WideCharToMultiByte");
        typedef int (*fl26capsf_apply_caps_t)(const char*);
    ]])
    m._cdef = true
end

local function load_dll(path)
    local n = ffi.C.fl26capsf_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
    if n > 0 then
        local w = ffi.new("uint16_t[?]", n)
        ffi.C.fl26capsf_MultiByteToWideChar(65001, 0, path, -1, w, n)
        local h = ffi.C.fl26capsf_LoadLibraryW(w)
        if h ~= nil then return h end
    end
    return ffi.C.fl26capsf_LoadLibraryA(path)
end

local function utf8_to_acp(path)
    if ffi == nil then return path end
    local wn = ffi.C.fl26capsf_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
    if wn <= 0 then return path end
    local w = ffi.new("uint16_t[?]", wn)
    ffi.C.fl26capsf_MultiByteToWideChar(65001, 0, path, -1, w, wn)
    local an = ffi.C.fl26capsf_WideCharToMultiByte(0, 0, w, -1, nil, 0, nil, nil)
    if an <= 1 then return path end
    local a = ffi.new("char[?]", an)
    ffi.C.fl26capsf_WideCharToMultiByte(0, 0, w, -1, a, an, nil, nil)
    return ffi.string(a)
end

local function unhex(s)
    local out = {}
    for i = 1, #s, 2 do
        out[#out + 1] = string.char(tonumber(string.sub(s, i, i + 1), 16))
    end
    return table.concat(out)
end

-- Pure Sider-sandbox fallback: parses fl26caps.lua directly using io.open + memory.read/write (no pcall/dofile!)
local function apply_lua_fallback(lua_path)
    local f = io.open(utf8_to_acp(lua_path), "rb") or io.open(lua_path, "rb")
    if not f then
        log("fl26caps_fast: fallback could not open " .. lua_path)
        return false
    end
    local content = f:read("*a")
    f:close()
    if not content or #content == 0 then
        log("fl26caps_fast: fallback read empty fl26caps.lua")
        return false
    end

    local pages, items = {}, {}
    local in_pages = false
    for line in content:gmatch("[^\r\n]+") do
        local s = line:match("^%s*(.-)%s*$")
        if s ~= "" and s:sub(1, 2) ~= "--" then
            if not in_pages and s:find("PAGES%s*=%s*{") then
                in_pages = true
                s = s:gsub("^.-PAGES%s*=%s*{", "")
            end
            if in_pages then
                local before = s:match("^(.-)}") or s
                before = before:gsub("%-%-.*$", "")
                for hx in before:gmatch("0[xX]([0-9a-fA-F]+)") do
                    pages[#pages + 1] = tonumber(hx, 16)
                end
                if s:find("}") then in_pages = false end
            elseif s:sub(1, 1) == "{" then
                local va_s = s:match("va%s*=%s*0[xX]([0-9a-fA-F]+)")
                local old_s = s:match('old%s*=%s*"([0-9a-fA-F]+)"')
                local new_s = s:match('new%s*=%s*"([0-9a-fA-F]+)"')
                if va_s and old_s and new_s and #old_s == #new_s and (#old_s % 2 == 0) then
                    items[#items + 1] = { va = tonumber(va_s, 16), old = unhex(old_s), new = unhex(new_s) }
                end
            end
        end
    end
    if #items == 0 then
        log("fl26caps_fast: fallback parsed 0 patches from fl26caps.lua")
        return false
    end

    if #pages > 0 then
        if ffi == nil then
            log("fl26caps_fast: fallback needs ffi to reserve extra pages (set luajit.ext.enabled = 1)")
            return false
        end
        for _, pg in ipairs(pages) do
            local p = ffi.C.fl26capsf_VirtualAlloc(ffi.cast("void*", pg), 0x1000, 0x3000, 0x40)
            local got = p ~= nil and tonumber(ffi.cast("uint64_t", p)) or 0
            if got ~= pg then
                p = ffi.C.fl26capsf_VirtualAlloc(ffi.cast("void*", pg), 0x1000, 0x1000, 0x40)
                got = p ~= nil and tonumber(ffi.cast("uint64_t", p)) or 0
            end
            if got ~= pg then
                log(string.format("fl26caps_fast: fallback VirtualAlloc failed for 0x%x -- ABORTED", pg))
                return false
            end
        end
    end

    -- Pass 1: verify ALL sites before touching a single byte
    local bad, already = 0, 0
    for i = 1, #items do
        local it = items[i]
        local cur = memory.read(it.va, #it.old)
        if cur ~= it.old then
            bad = bad + 1
            if cur == it.new then already = already + 1 end
        end
    end
    if bad > 0 then
        if already == #items then
            log(string.format("fl26caps_fast: fallback detected all %d patches already applied", #items))
            return true
        end
        log(string.format("fl26caps_fast: fallback ABORTED (%d/%d mismatches; nothing written)", bad, #items))
        return false
    end

    -- Pass 2: apply all sites
    for i = 1, #items do
        local it = items[i]
        memory.write(it.va, it.new)
    end
    log(string.format("fl26caps_fast: fallback applied all %d patches from fl26caps.lua", #items))
    return true
end

function m.init(ctx)
    local sep = string.char(92)
    local mod_dir = ctx._fl26perf_mod_dir or (ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules")
    local lua_path = mod_dir .. sep .. "fl26caps.lua"
    local bin_path = mod_dir .. sep .. "fl26caps.bin"

    if ffi == nil then
        log("fl26caps_fast: ffi unavailable (set luajit.ext.enabled = 1) -- using Lua fallback")
        apply_lua_fallback(lua_path)
        return
    end
    ensure_cdef()

    local dll = ctx._fl26perf_dll
    if dll == nil then
        dll = load_dll(mod_dir .. sep .. "fl26perf.dll")
    end
    if dll == nil then
        log("fl26caps_fast: failed to load fl26perf.dll -- using Lua fallback")
        apply_lua_fallback(lua_path)
        return
    end
    local fn = ffi.C.fl26capsf_GetProcAddress(dll, "fl26perf_apply_caps")
    if fn == nil then
        log("fl26caps_fast: missing fl26perf_apply_caps export -- using Lua fallback")
        apply_lua_fallback(lua_path)
        return
    end

    local apply_fn = ffi.cast("fl26capsf_apply_caps_t", fn)
    -- Prefer the user's own fl26caps.lua (100% patchset match); fall back to fl26caps.bin if .lua is absent
    local res = tonumber(apply_fn(lua_path))
    local src = "fl26caps.lua"
    if res == -1 then
        res = tonumber(apply_fn(bin_path))
        src = "fl26caps.bin"
    end
    if res > 0 then
        log(string.format("fl26caps_fast: applied all %d patches natively (%s)", res, src))
    elseif res == -9 then
        log(string.format("fl26caps_fast: ABORTED (-9: exe bytes mismatch %s; nothing written)", src))
    else
        log(string.format("fl26caps_fast: native applier returned %d (%s) -- using Lua fallback", res, src))
        apply_lua_fallback(lua_path)
    end
end

return m
