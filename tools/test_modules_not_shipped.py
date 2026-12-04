"""python tools/test_modules_not_shipped.py

msterenergy_ (ticket 24.11.2026, GigaPack 1.0 + another package): a package of others shipped
fl26swiss and friends changed by an unmerged pull request; the career crashed after two matches,
and "4. After a start: check" said the world works as built. leaguebuilder.modules_not_shipped
now names every module of ours that is not this Mod Studio's own bytes, and a lua.module line of
ours that loads it from another folder, and the check fails with them. No window, no game.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def write(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def main():
    root = tempfile.mkdtemp(prefix="fl26-notshipped-")
    keep = B.pack_dir
    try:
        pack = os.path.join(root, "pack")
        pm = os.path.join(pack, "modules")
        write(os.path.join(pack, "modules.txt"), "fl26caps\nfl26swiss\n")
        write(os.path.join(pm, "fl26caps.lua"), "-- caps fl26\n")
        write(os.path.join(pm, "fl26caps.fl27.lua"), "-- caps fl27\n")
        write(os.path.join(pm, "fl26swiss.lua"), "-- swiss\n")
        write(os.path.join(pm, "fl26swiss.dll"), b"MZ swiss" * 20)
        B.pack_dir = lambda: pack

        def game(exe):
            g = os.path.join(root, exe[:-4])
            write(os.path.join(g, exe), b"MZ")
            md = os.path.join(g, "SiderAddons", "modules")
            for f in ("fl26caps.lua", "fl26swiss.lua", "fl26swiss.dll"):
                src = os.path.join(pm, "fl26caps.fl27.lua") if exe == "FL_2027.exe" and f == "fl26caps.lua" \
                    else os.path.join(pm, f)
                write(os.path.join(md, f), open(src, "rb").read())
            write(os.path.join(md, "kits.lua"), "-- someone else's\n")
            write(os.path.join(g, "SiderAddons", "sider.ini"),
                  "[sider]\nlua.enabled = 1\nlua.module = \"fl26caps.lua\"\nlua.module = \"fl26swiss.lua\"\n"
                  "lua.module = \"kits.lua\"\n")
            return g, md

        g, md = game("FL_2026.exe")
        ok("FL26: the pack's own modules: nothing named", B.modules_not_shipped(g) == [])
        g7, md7 = game("FL_2027.exe")
        ok("FL27: fl26caps.lua is the pack's FL 2027 copy: nothing named", B.modules_not_shipped(g7) == [])
        write(os.path.join(md7, "fl26caps.lua"), open(os.path.join(pm, "fl26caps.lua"), "rb").read())
        ok("FL27 with FL26's fl26caps.lua: named",
           [f for f, _w in B.modules_not_shipped(g7)] == ["fl26caps.lua"])

        write(os.path.join(md, "fl26swiss.lua"), "-- swiss changed by another package\n")
        got = B.modules_not_shipped(g)
        ok("a changed fl26swiss.lua is named (%s)" % got, got == [("fl26swiss.lua", "not the bytes Mod Studio installs")])
        write(os.path.join(md, "fl26swiss.lua"), "-- swiss\n")
        write(os.path.join(md, "fl26swiss.dll"), b"MZ other" * 20)
        ok("a changed DLL is named", [f for f, _w in B.modules_not_shipped(g)] == ["fl26swiss.dll"])
        write(os.path.join(md, "fl26swiss.dll"), b"MZ swiss" * 20)
        write(os.path.join(md, "kits.lua"), "-- changed, not ours\n")
        ok("a module of others is not judged", B.modules_not_shipped(g) == [])

        write(os.path.join(md, "brasil", "fl26swiss.lua"), "-- a package's own copy\n")
        write(os.path.join(g, "SiderAddons", "sider.ini"),
              "[sider]\nlua.enabled = 1\nlua.module = \"fl26caps.lua\"\nlua.module = \"brasil\\fl26swiss.lua\"\n"
              ";lua.module = \"other\\fl26caps.lua\"\n")
        got = B.modules_not_shipped(g)
        ok("ours loaded from another folder is named once, a line switched off is not (%s)" % got,
           got == [("brasil\\fl26swiss.lua", "loaded from another folder")])

        # 4. After a start: check fails with them, and says what to do
        write(os.path.join(g, "SiderAddons", "sider.log"), "[fl26caps.lua] ok\n")
        out = []
        B.check(g, log=out.append)
        text = "\n".join(out)
        ok("the check names the file and says Install now", "brasil\\fl26swiss.lua" in text and "Install now" in text)
        ok("... and says something is wrong", out[-1].startswith("something is wrong"))

        B.pack_dir = lambda: (_ for _ in ()).throw(B.BuildError("no pack"))
        ok("no pack: nothing named, no error", B.modules_not_shipped(g) == [])
    finally:
        B.pack_dir = keep
        shutil.rmtree(root, ignore_errors=True)
    print("all %d checks passed" % N)


if __name__ == "__main__":
    main()
