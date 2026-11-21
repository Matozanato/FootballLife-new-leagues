"""python tools/test_boots_hidden.py

t2_ecom 21.11.2026: a boots add-on did nothing with GigaPack. A world carries its own BootsList.bin /
GloveList.bin (lbboots: a line for every new player), and sider serves the content folder listed
first, so a boots pack listed below the world never has its list read. Checks now says so and how
to change it (the pack above the world)."""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from modstudio import checks
from modstudio.siderini import SiderIni

N = 0
BOOTS = "common/character0/model/character/boots/BootsList.bin"
GLOVES = "common/character0/model/character/glove/GloveList.bin"


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


class Game:
    def __init__(self, root):
        self.sider_dir = os.path.join(root, "SiderAddons")


def put(p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(b"x")


def folder(sider, name, files, world=False):
    d = os.path.join(sider, "livecpk", name)
    os.makedirs(d, exist_ok=True)
    for f in files:
        put(os.path.join(d, f.replace("/", os.sep)))
    if world:
        open(os.path.join(d, "fl26world.txt"), "w").write("world\n")


def ini(*roots):
    lines = ["[sider]"] + ['%scpk.root = ".\\livecpk\\%s"' % (";" if off else "", r) for r, off in roots]
    return SiderIni(lines)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        g = Game(tmp)
        s = g.sider_dir
        folder(s, "_FL26Megapack", [BOOTS, GLOVES], world=True)
        folder(s, "Boots AddOn", [BOOTS])
        folder(s, "Gloves pack", [GLOVES])
        folder(s, "Faces", ["common/x.bin"])
        out = checks.boots_problems(g, ini(("_FL26Megapack", 0), ("Boots AddOn", 0), ("Faces", 0)))
        ok("a boots pack below the world: one warning", len(out) == 1 and out[0][0] == "warn")
        ok("  it names the pack, the world and the way out: %s" % out[0][2],
           "Boots AddOn" in out[0][2] and "_FL26Megapack" in out[0][2] and "Up" in out[0][2]
           and out[0][3] == "Roots")
        ok("a boots pack above the world: nothing",
           checks.boots_problems(g, ini(("Boots AddOn", 0), ("_FL26Megapack", 0))) == [])
        ok("a pack switched off: nothing",
           checks.boots_problems(g, ini(("_FL26Megapack", 0), ("Boots AddOn", 1))) == [])
        out = checks.boots_problems(g, ini(("_FL26Megapack", 0), ("Gloves pack", 0)))
        ok("a gloves pack below the world: named as gloves", len(out) == 1 and "gloves" in out[0][2]
           and "boots /" not in out[0][2])
        folder(s, "_FL26Old", [], world=True)
        ok("a world without its own lists hides nothing",
           checks.boots_problems(g, ini(("_FL26Old", 0), ("Boots AddOn", 0))) == [])
        folder(s, "_FL26Second", [BOOTS], world=True)
        ok("a second world of ours below the first is not a boots pack",
           checks.boots_problems(g, ini(("_FL26Megapack", 0), ("_FL26Second", 0))) == [])
        ok("no world: nothing", checks.boots_problems(g, ini(("Boots AddOn", 0), ("Faces", 0))) == [])
    print("1..%d" % N)


if __name__ == "__main__":
    main()
