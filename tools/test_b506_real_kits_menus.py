"""python test_b506_real_kits_menus.py -- B506 (Discord 20.11.2026, GigaPack 1.0): a new club with real
Kit Server kits wore the kit Build lent it in every menu (ML Team info, Player info) until the first
match of the session, because Kit Server puts its kit on a team only at set_kits and the menus read
UniformParameter.bin.  mkkits --real: the club's definitions point at its own kit's textures, copied
into the world under Asset/.../#windx11, with the kit's shirt colours."""
import json, os, struct, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkkits as K

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def donor(var):
    """a 120-byte definition shaped like 1_DEF_1st_realUni.bin: colours at 4, names at 40"""
    b = bytearray(120)
    b[4:7], b[7:10] = bytes((0x10, 0x61, 0x3a)), bytes((0x10, 0x61, 0x3a))
    for k, suf in enumerate(("", "_back", "_chest", "_leg", "_name")):
        b[40 + 16 * k:56 + 16 * k] = ("u0001%s%s" % (var, suf)).encode().ljust(16, b"\0")
    return bytes(b)


def names(blob):
    return [blob[40 + 16 * k:56 + 16 * k].rstrip(b"\0").decode() for k in range(5)]


def put(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(data)


def kit(folder, var, files, cfg):
    for f in files:
        put(os.path.join(folder, var, f + ".ftex"), ("tex " + f).encode())
    put(os.path.join(folder, var, "config.txt"), cfg.encode())


def main():
    with tempfile.TemporaryDirectory() as tmp:
        club = os.path.join(tmp, "kits", "Nueva Chicago")
        kit(club, "p1", ["u9001p1", "u9001p1_back", "u9001p1_leg", "u9001p1_name"],
            "KitFile=u9001p1\nBackNumbersFile=u9001p1_back\nLegNumbersFile=u9001p1_leg\n"
            "NameFontFile=u9001p1_name\nChestNumbersFile=\nShirtColor1=#080808 ; black\n"
            "ShirtColor2=\"#00a431\"\n")
        kit(club, "g1", ["gk"], "KitFile=gk\nUniColor_Color1=#ff8800\n")
        put(os.path.join(club, "p2", "config.txt"), b"KitFile=missing\n")   # no texture: lent kit stays
        lent = {k: donor(v) for k, v in (("1st_realUni", "p1"), ("2nd_realUni", "p2"),
                                         ("3rd_realUni", "p3"), ("GK1st_realUni", "g1"))}
        other = {k: donor("p9") for k in lent}
        pairs = [((73348, "Nueva Chicago"), (4326, dict(lent))), ((72289, "Adelaide"), (17, dict(other)))]
        root = os.path.join(tmp, "world")
        out, n, copied = K.dressed_real(pairs, {73348: club}, root)
        d = dict((tid, b) for (tid, _), (_, b) in out)
        p1 = d[73348]["1st_realUni"]
        ok("1st points at the club's own kit: %s" % names(p1),
           names(p1) == ["u73348p1", "u73348p1_back", "u0001p1_chest", "u73348p1_leg", "u73348p1_name"])
        ok("its shirt colours (#080808 / #00a431)", K.colours_of(p1)[:2] == [(8, 8, 8), (0, 0xa4, 0x31)])
        ok("the rest of the definition is the lent one", p1[:4] == lent["1st_realUni"][:4]
           and p1[10:40] == lent["1st_realUni"][10:40])
        tex = os.path.join(root, K.TEXTURE_DIR.replace("/", os.sep))
        ok("its textures copied under the names the definition gives",
           sorted(os.listdir(tex)) == sorted(["u73348p1.ftex", "u73348p1_back.ftex", "u73348p1_leg.ftex",
                                              "u73348p1_name.ftex", "u73348g1.ftex"])
           and open(os.path.join(tex, "u73348p1.ftex"), "rb").read() == b"tex u9001p1")
        g1 = d[73348]["GK1st_realUni"]
        ok("goalkeeper: g1 kit, numbers stay the lent ones, UniColor colour taken",
           names(g1) == ["u73348g1", "u0001g1_back", "u0001g1_chest", "u0001g1_leg", "u0001g1_name"]
           and K.colours_of(g1)[:2] == [(255, 0x88, 0), (255, 0x88, 0)])
        ok("a kit without its texture keeps the lent definition", d[73348]["2nd_realUni"] == lent["2nd_realUni"])
        ok("a kit the folder does not have (p3) keeps the lent definition", d[73348]["3rd_realUni"] == lent["3rd_realUni"])
        ok("a club without Kit Server kits is not touched", d[72289] == other)
        ok("counted: 1 club, 5 textures", (n, copied) == (1, 5))
        ok("names fit the 16-byte slots", all(len(x) < 16 for x in names(p1)))

        # through the command line: --real with --archive writes our entries into UniformParameter.bin
        rj = os.path.join(tmp, "real.json")
        json.dump({"73348": club}, open(rj, "w"))
        out2, _n, _c = K.dressed_real(pairs, {}, None)
        ok("no --real: nothing changes", [b for _p, (_d, b) in out2] == [b for _p, (_d, b) in pairs])
        arc = K.repack([], out)
        cnt = struct.unpack_from("<I", arc, 0)[0]
        ok("repacked with the club's own definitions (%d entries)" % cnt, p1 in arc and cnt == 8)
    print("1..%d" % N)


if __name__ == "__main__":
    main()
