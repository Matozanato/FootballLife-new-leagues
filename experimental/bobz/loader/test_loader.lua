local filename = assert(arg[1], "Supply a generated brasil_config.lua")
local m = assert(loadfile(filename))()
local function parse(s) return m.parse(s:gmatch("[^\r\n]+")) end
local plan = parse([[
world _Example
jline fl26_join_chain_fields 851 852
xline fl26_swiss_brgrid 853 514 2 2 1 99001 99002 2 99002 99001
lpname 853 Island Cup
lpoculta 854
]])
assert(#plan.join == 1 and #plan.swiss == 1 and plan.join[1][2][2] == 852)
assert(plan.swiss[1][2][10] == 99001 and plan.names[1][2] == "Island Cup")
assert(plan.ocultas[1] == 854)
assert(not pcall(parse,"jline unknown 1 2"))
assert(not pcall(parse,"xline fl26_swiss_brgrid 1 4294967296"))
assert(not pcall(parse,"brdivision 1 2 3 4 5"))
local regional = parse("rgroup 855 tier=1 size=10 up=0 down=2 slot=1")
assert(regional.join[1][1]=="fl26_join_regional")
for leg=1,2 do
    local ctx = { tournament_id=50000, match_info=53, match_leg=leg }
    local options = m.desempate_regional(ctx,{extra_time=1,penalties=1})
    assert(options.extra_time==0 and options.penalties==leg-1)
end
print("Loader parser and knockout policies passed")

-- Optional integration check with the two private builds in this process.
if arg[2]=="native" then
    ffi=require("ffi")
    ffi.cdef[[
        void* GetModuleHandleA(const char*);
        void* GetProcAddress(void*, const char*);
    ]]
    local load_config
    for i=1,64 do
        local name, value=debug.getupvalue(m.init,i)
        if name=="load_config" then load_config=value; break end
    end
    assert(load_config,"Run the source loader with debug symbols")
    local join=assert(ffi.C.GetModuleHandleA("fl26join.dll"))
    local sample=assert(ffi.C.GetModuleHandleA(arg[3] or "competition.dll"))
    load_config(join,plan.join)
    load_config(sample,plan.swiss)
    assert(not pcall(load_config,join,{{"fl26_join_chain_fields",{1024}}}))
    print("Registration DLL and native fixture API passed")
end
