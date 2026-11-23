"""Team of the Month / Season with GigaPack (Coutinho, xlgyo 23.11.2026): of National League South's
11 places only 3 were filled, all with the user's club's players. The awards' collector added every
line-up entry to the candidate of the index its key's word gives (0x140fc1b59 movzx edi, ax;
shl rdi, 4), and every player past 65534 has the word 0xffff: all of the new players were one
candidate. fl26match's stub there gives such a player his own index, found by his id.

  - tools/native/test_match_totm.c: the stub run natively (words below 0xffff unchanged, the word
    0xffff -> the player's own index, unknown ids / id 0 / past the bound -> 0xffff as before,
    rax rcx rdx r8-r11 kept);
  - against each exe: the site's bytes, the candidates' bound at 0x140fc1798 and fl26caps' patch of
    it to 180017, the accumulation after the site using rdi, and no rel32 jump or call landing
    inside the 7 rewritten bytes;
  - it is the exe's only "movzx e?, ?x; shl r?, 4" followed by a count at +0xc.

    python tools/test_match_totm.py [exe ...]

Needs zig (ZIG, PATH, or D:/dev/tools/zig-*/zig.exe); without it the native part is skipped.
Exes: the arguments, else FL 2027's of the test rigs; none found = the exe part skipped.
"""
import glob, os, re, shutil, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = os.path.join(HERE, "native")
CAPS = os.path.join(HERE, "..", "sider", "fl26caps.fl27.lua")
DEFAULT_EXES = [r"E:\FL\FL27\clean\Football Life 2027\FL_2027.exe",
                r"E:\FL\FL27\clean-master\Football Life 2027\FL_2027.exe"]
SITE, N_VA = 0x140fc1b59, 0x140fc1798
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


def find_zig():
    z = os.environ.get("ZIG")
    if z and os.path.exists(z):
        return z
    z = shutil.which("zig")
    if z:
        return z
    found = sorted(glob.glob("D:/dev/tools/zig-*/zig.exe"))
    return found[-1] if found else None


zig = find_zig()
if not zig:
    print("SKIPPED the native part: no zig (set ZIG to zig.exe)")
else:
    out = os.path.join(tempfile.mkdtemp(), "test_match_totm.exe")
    subprocess.run([zig, "cc", "-target", "x86_64-windows-gnu", "-O2", "-fno-sanitize=undefined", "-w",
                    os.path.join(NATIVE, "test_match_totm.c"), "-o", out, "-lkernel32"], check=True, cwd=NATIVE)
    r = subprocess.run([out], capture_output=True, text=True, timeout=120)
    sys.stdout.write(r.stdout)
    ok(r.returncode == 0 and "all checks passed" in r.stdout, "the stub, natively")

caps = open(CAPS, encoding="utf-8").read()
ok('va=0x140fc1798, old="4181fe31750000", new="4181fe31bf0200"' in caps,
   "fl26caps.fl27.lua raises the candidates' bound to 180017")
src = open(os.path.join(NATIVE, "fl26match.c"), encoding="utf-8").read()
ok('is(t, "0fb7f848c1e7048b7584")' in src and 'is(tn, "4181fe")' in src, "fl26match checks the site's bytes before it writes")

seen = 0
for path in sys.argv[1:] or DEFAULT_EXES:
    if not os.path.exists(path):
        print("skip (missing) %s" % path)
        continue
    seen += 1
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3c)[0]
    n = struct.unpack_from("<H", d, pe + 6)[0]
    osz = struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<Q", d, pe + 24 + 24)[0]
    secs = []
    for i in range(n):
        s = pe + 24 + osz + 40 * i
        vs, va, rs, ro = struct.unpack_from("<IIII", d, s + 8)
        secs.append((base + va, max(vs, rs), ro, struct.unpack_from("<I", d, s + 36)[0]))

    def rd(a, k):
        for va, sz, ro, ch in secs:
            if va <= a < va + sz:
                return d[ro + a - va: ro + a - va + k]
        return b""
    print(os.path.basename(os.path.dirname(path)) + "\\" + os.path.basename(path))
    ok(rd(SITE, 10) == bytes.fromhex("0fb7f848c1e7048b7584"), "  site: movzx edi, ax; shl rdi, 4; mov esi, [rbp-0x7c]")
    ok(rd(N_VA, 7) == bytes.fromhex("4181fe31750000"), "  the candidates' bound at 0x140fc1798 (cmp r14d, 30001)")
    # the accumulation: rcx = [[rbp-0x40]+0x28] + rdi; inc dword [rcx+0xc]
    tail = rd(SITE, 0x60)
    ok(re.search(rb"\x48\x03\xcf.{0,4}\xff\x41\x0c", tail, re.S) is not None or
       re.search(rb"\x48\x8d\x0c\x38.{0,4}\xff\x41\x0c", tail, re.S) is not None or
       re.search(rb"\x48\x01\xf9.{0,4}\xff\x41\x0c", tail, re.S) is not None,
       "  after it the candidate at rdi gets its count (+0xc)")
    inside = sites = 0
    for va, sz, ro, ch in secs:
        if not ch & 0x20000000:
            continue
        blob = d[ro: ro + sz]
        for mt in re.finditer(rb"[\xe8\xe9]", blob):
            i = mt.start()
            if i + 5 <= len(blob) and SITE < va + i + 5 + struct.unpack_from("<i", blob, i + 1)[0] < SITE + 7:
                inside += 1
        for mt in re.finditer(rb"\x0f[\x80-\x8f]", blob):
            i = mt.start()
            if i + 6 <= len(blob) and SITE < va + i + 6 + struct.unpack_from("<i", blob, i + 2)[0] < SITE + 7:
                inside += 1
        for mt in re.finditer(rb"[\x70-\x7f\xeb]", blob):
            i = mt.start()
            if i + 2 <= len(blob) and SITE < va + i + 2 + struct.unpack_from("<b", blob, i + 1)[0] < SITE + 7:
                # a short jump's target inside: only counts if the byte is really a jump (near the site)
                if SITE - 0x90 <= va + i < SITE + 0x90:
                    inside += 1
        for mt in re.finditer(rb"\x0f\xb7[\xc0-\xff]\x48\xc1[\xe0-\xe7]\x04", blob):
            w = blob[mt.start(): mt.start() + 0x60]
            if re.search(rb"\xff[\x40-\x47]\x0c", w):
                sites += 1
    ok(inside == 0, "  no jump or call lands inside the 7 rewritten bytes (%d)" % inside)
    ok(sites == 1, "  the only such accumulation in the exe (%d)" % sites)

if not seen:
    print("SKIPPED the exe checks: no exe found")
print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
