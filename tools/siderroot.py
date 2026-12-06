"""python siderroot.py <_FL26Root>   -> make that the one active _FL26* cpk.root in sider.ini

Every test world is a livecpk root, and only one of them may be live at a time or the
pesdb tables layer in an order nobody asked for.  This comments out every _FL26 root and
uncomments (or inserts, above the first root) the one named. Use --require-livecpk for a world whose runtime depends on
its tables being loaded. Prints what is active.
"""
import os, re, sys

INI = os.path.join(os.environ.get("FL26_DIR", r"C:\Football Life 2026"), "SiderAddons", "sider.ini")
LIVECPK = re.compile(r"^\s*livecpk\.enabled\s*=", re.I)
# a cpk.root line, on or off: a comment mark and any words before the key are the "off"
ROOT_LINE = re.compile(r"^\s*(?:[;#].*?)?(?P<body>cpk\.root\s*=.*)$")


def enable_livecpk(lines):
    """Write one active setting. Listing roots does not turn on Sider's file replacement."""
    positions = [i for i, line in enumerate(lines) if LIVECPK.match(line)]
    if positions:
        lines[positions[0]] = "livecpk.enabled = 1"
        for i in reversed(positions[1:]):
            del lines[i]
    else:
        section = next((i for i, line in enumerate(lines) if line.strip().lower() == "[sider]"), -1)
        lines.insert(section + 1, "livecpk.enabled = 1")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    want = sys.argv[1]
    lines = open(INI, encoding="utf-8", errors="replace").read().splitlines()
    # Match the root's own name, not a substring of the line.  Asking for _FL26Reg3 while
    # _FL26Reg39 is also listed used to activate _FL26Reg39 and say so in a line that reads
    # almost the same, which is a whole boot spent measuring the wrong world.
    def rootname(line):
        v = line.split("=", 1)[1].strip().strip('"').strip("'") if "=" in line else ""
        return v.replace("/", "\\").rstrip("\\").rsplit("\\", 1)[-1]

    # B588 (zeklock 06.12.): a root switched off on Content folders reads "; cpk.root = ..."
    # (siderini.py: ";" or "#", any text before the key). Only "#" was taken off here, so the
    # world's own line went unseen and a new one went in on every switch: _FL26Megapack listed
    # three times. A switched-off line of any mark is the same root; a root listed more than once
    # keeps its first line and the others go (they say nothing the first one does not).
    out, found, seen = [], False, set()
    for l in lines:
        m = ROOT_LINE.match(l)
        if m and "_FL26" in m.group("body"):
            s = m.group("body").strip()
            name = rootname(s).lower()
            if name in seen:
                continue
            seen.add(name)
            if rootname(s) == want:
                l, found = s, True
            else:
                l = "#" + s
        out.append(l)
    if not found:
        first = next((i for i, l in enumerate(out) if l.strip().startswith("cpk.root")), len(out))
        out.insert(first, r'cpk.root = ".\livecpk\%s"' % want)
    if "--require-livecpk" in sys.argv[2:]:
        enable_livecpk(out)
    open(INI, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("active:", [l for l in out if l.strip().startswith("cpk.root") and "_FL26" in l])
    return 0


if __name__ == "__main__":
    sys.exit(main())
