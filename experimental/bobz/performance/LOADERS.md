# FL26Perf Lua loaders

The three scripts bridge a Windows x64 Sider 7 profile and the matching FL26Perf DLL. Obtain Sider separately. Enable luajit.ext.enabled = 1 for native use. Only use a disposable profile with local, trusted builds and a compatible capacity set. No game files, capacity payloads or runtime binaries are provided here.

## Load order

1. Put the three scripts and fl26perf.dll together under modules. Register fl26perf_boot.lua first in the Lua module list. It retains registered callbacks for the lifetime of the shared context and wraps memory writes to already writable private heap pages when the relevant memory library is available. These wrappers affect subsequent modules even if the DLL fails to load.
2. At the normal capacity step register fl26caps_fast.lua instead of fl26caps.lua. Keep the original generated fl26caps.lua as input only. Do not combine multiple capacity loaders or overlapping cache providers.
3. Keep the Studio initialization order and load fl26perf.lua after fl26seasonend.lua. It reads the DLL handle saved by the first script or tries to load the same local DLL. A successful load alone does not prove that every optimization was installed.

## Native contract

| Export | Return | Arguments in order |
|---|---|---|
| fl26perf_boot | int | uint64_t Sider base, uint64_t executable base, uint32_t flags, const char* modules directory |
| fl26perf_apply_caps | int | const char* input path |
| fl26perf_game | int | uint64_t executable base, uint32_t flags |
| fl26perf_set_match | void | int state, 1 for set_teams and 0 for context_reset |

The scripts request all flag bits. The reference C game initializer excludes the menu frame cap, its gate and the Swiss call audit by default before applying environment overrides. Match events alone cannot establish an active frame cap.

The native capacity reader first tries Lua. A file-open failure (-1) triggers a binary input attempt. A positive count can also indicate an already applied set. A mismatch (-9) stops the script without attempting the Lua path again. Other nonpositive results can invoke the fallback. The fallback recognizes a limited generated table format, ignores unrecognized entries and checks only parsed entries. It may reserve pages before checking their prior contents. Do not assume rollback. Stop on unexpected counts or errors, verify the private input and restart a clean session.

## Check without a game

From this directory with Python and Lupa providing LuaJIT 2.1, compile the scripts without calling their initialization functions.

~~~powershell
python -B -c "from pathlib import Path; from lupa.luajit21 import LuaRuntime; vm=LuaRuntime(); [vm.compile(Path(f).read_text(encoding='utf8')) for f in ('fl26perf_boot.lua','fl26caps_fast.lua','fl26perf.lua')]"
~~~

In an isolated mock context, callback registration should retain the function, set_teams and context_reset should pass 1 then 0 to a stub setter, and a single fake capacity entry should write once, skip an already updated entry and reject a mismatch. The offline checks do not validate real Sider startup, heap behavior, address compatibility or performance.
