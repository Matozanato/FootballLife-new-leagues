"""Forward Time speed fixes from the Real Master League team (24.11.2026) in fl26compcache:
  #1 0x1414bb650 ResolveManagedTeamSlot, mode 1 answered without walking the teams, from the teams
     of type 1 (the national teams) alone;
  #2 0x141508b40 retirement-match check, the "will retire" flag tested before the two lookups.

Two parts:
  - the exe's bytes: the RML findings' sites, and the masked hashes fl26compcache.c checks before it
    patches (FL_2027.exe 1.2, and every other FL_2027.exe given), read from the file;
  - tools/native/test_compcache_rml.c: the exe mapped at its own base, the game's own functions run on
    made-up tables, original against patched, every answer compared (see that file).

    python tools/test_compcache_rml.py [FL_2027.exe ...]

The exe: the arguments, else $FL27_EXE, else E:/FL/FL27/clean/Football Life 2027/FL_2027.exe (read
only; the game is not started). Without an exe or zig the test says so and is skipped.
"""
import glob, os, re, shutil, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = os.path.join(HERE, "native")
SRC = os.path.join(NATIVE, "fl26compcache.c")
DEFAULT_EXE = "E:/FL/FL27/clean/Football Life 2027/FL_2027.exe"


def find_zig():
    z = os.environ.get("ZIG")
    if z and os.path.exists(z):
        return z
    z = shutil.which("zig")
    if z:
        return z
    found = sorted(glob.glob("D:/dev/tools/zig-*/zig.exe"))
    return found[-1] if found else None


def reader(path):
    data = open(path, "rb").read()
    pe = struct.unpack_from("<I", data, 0x3c)[0]
    ns = struct.unpack_from("<H", data, pe + 6)[0]
    opt = struct.unpack_from("<H", data, pe + 20)[0]
    secs = []
    for i in range(ns):
        o = pe + 24 + opt + 40 * i
        vs, va, raw, ptr = struct.unpack_from("<IIII", data, o + 8)
        secs.append((va, max(vs, raw), ptr))

    def read(va, n):
        rva = va - 0x140000000
        for sva, size, ptr in secs:
            if sva <= rva < sva + size:
                return data[ptr + rva - sva: ptr + rva - sva + n]
        raise KeyError(hex(va))
    return read


def masked_fnv(b, masks):
    h = 0xcbf29ce484222325
    for i, c in enumerate(b):
        if any(m <= i < m + 4 for m in masks):
            c = 0
        h = ((h ^ c) * 0x100000001b3) & 0xffffffffffffffff
    return h


def source_consts():
    src = open(SRC, encoding="utf-8").read()
    num = lambda name: int(re.search(r"#define %s\s+(0x[0-9a-fA-F]+)" % name, src).group(1), 16)
    masks = [[int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]+", m)]
             for m in re.findall(r"static const uint32_t MASKS\[\d+\] = \{([^}]*)\}", src)]
    return {"slot": (0x140000000 + num("SLOT_FN"), num("SLOT_LEN"), num("SLOT_FNV"), masks[0]),
            "retirement": (0x140000000 + num("FW_FN"), num("FW_LEN"), num("FW_FNV"), masks[1])}


RML_SITES = [(0x1414BB671, "4533f64c8be9"), (0x1414BB8F1, "488bc6488b4c2450"),
             (0x141508C9A, "4c8d44245844897c2458"), (0x141508D02, "8b0d2c210102"), (0x141508C69, "488d3c30")]

exes = sys.argv[1:] or [os.environ.get("FL27_EXE") or DEFAULT_EXE]
exes = [e for e in exes if os.path.isfile(e)]
if not exes:
    print("SKIPPED: no FL_2027.exe (give its path, or set FL27_EXE)")
    sys.exit(0)

consts = source_consts()
for exe in exes:
    read = reader(exe)
    for va, hexb in RML_SITES:
        assert read(va, len(hexb) // 2).hex() == hexb, "%s: 0x%x is %s, the findings say %s" % (
            exe, va, read(va, len(hexb) // 2).hex(), hexb)
    for name, (va, n, want, masks) in consts.items():
        got = masked_fnv(read(va, n), masks)
        assert got == want, "%s: %s at 0x%x hashes to 0x%016x, fl26compcache.c expects 0x%016x" % (exe, name, va, got, want)
    print("%s: the RML sites and both checked functions as fl26compcache expects" % exe)

zig = find_zig()
if not zig:
    print("SKIPPED (native part): no zig (set ZIG to zig.exe)")
    sys.exit(0)
out = os.path.join(tempfile.mkdtemp(), "test_compcache_rml.exe")
subprocess.run([zig, "cc", "-target", "x86_64-windows-gnu", "-O2", "-fno-sanitize=undefined", "-w",
                "-Wl,--image-base=0x7ff500000000",
                os.path.join(NATIVE, "test_compcache_rml.c"), "-o", out, "-lkernel32"], check=True, cwd=NATIVE)
for exe in exes:
    r = subprocess.run([out, exe], capture_output=True, text=True, timeout=600)
    sys.stdout.write(r.stdout)
    assert r.returncode == 0, "fl26compcache's RML fixes differ from the game's code on %s" % exe
    assert ", 0 differences;" in r.stdout
print("ok")
