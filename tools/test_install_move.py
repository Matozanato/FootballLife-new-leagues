r"""python tools/test_install_move.py

0.5.0 (mato 30.11.: every change done within 10 minutes): Install of a zip unpacks it on the game's
disk (installer.work_dir, beside the game) and moves each file into the game instead of copying it
(Installer move_from). GigaPack 1.0 on the test PC: the install step 239 s -> 85 s, the clean-up of
the unpacked folder 35 s -> 4 s.

  - work_dir: %TEMP% on another disk than the game, room beside the game: beside the game; %TEMP%
    on the game's disk: %TEMP% as before; no room beside the game: %TEMP%; an unpack Mod Studio left
    beside the game long ago goes;
  - a zip unpacked and installed with move_from: every file in the game with the zip's bytes, gone
    from the unpacked folder, stamped with the zip's crc32 (keep_yours reads it), the record lists it;
  - a file already in the game (another version) is copied over as before (a snapshot of the old one),
    not moved; a file outside move_from (the world file the modules read) is copied;
  - a move that fails (another disk: OSError) copies;
  - without move_from nothing is moved (other callers as before).
A fake Sider folder in a temp folder. No game.
"""
import os, shutil, sys, tempfile, time, zipfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from modstudio import installer as I
from modstudio.siderini import SiderIni
from test_install_stop import Game, put, ok

import test_install_stop as T


def make_zip(path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("livecpk/Faces/common/face.bin", b"face" * 500)
        z.writestr("livecpk/Faces/common/deep/a.dds", b"dds" * 300)
        z.writestr("livecpk/Boots/common/boot.bin", b"new boot")


def files(d):
    out = {}
    for top, _dirs, fs in os.walk(d):
        for f in fs:
            p = os.path.join(top, f)
            out[os.path.relpath(p, d)] = open(p, "rb").read()
    return out


def main():
    tmp = tempfile.mkdtemp(prefix="fl26_move_")
    real_free, real_same, real_replace = I.free, I.same_disk, os.replace
    try:
        z = os.path.join(tmp, "Pack.zip")
        make_zip(z)
        near = os.path.join(tmp, "game", "SiderAddons")
        os.makedirs(near)

        # ---- work_dir
        I.same_disk = lambda a, b: False
        w = I.work_dir(z, near)
        ok("%TEMP% on another disk, room beside the game: unpacked beside the game",
           os.path.normcase(w).startswith(os.path.normcase(os.path.join(near, I.BESIDE))))
        old = os.path.join(near, I.BESIDE, "fl26ms_left")
        os.makedirs(os.path.join(old, "x"))
        os.utime(old, (time.time() - I.STALE - 60,) * 2)
        fresh = os.path.join(near, I.BESIDE, "fl26ms_now")
        os.makedirs(fresh)
        w2 = I.work_dir(z, near)
        ok("an unpack left beside the game long ago goes, a fresh one stays",
           not os.path.exists(old) and os.path.isdir(fresh) and os.path.isdir(w2))
        shutil.rmtree(w2)
        shutil.rmtree(fresh)
        I.same_disk = lambda a, b: True
        w3 = I.work_dir(z, near)
        ok("%TEMP% on the game's disk: %TEMP% as before",
           os.path.normcase(os.path.dirname(w3)) == os.path.normcase(os.path.abspath(tempfile.gettempdir())))
        shutil.rmtree(w3)
        I.same_disk = lambda a, b: False
        tmpd = os.path.normcase(os.path.abspath(tempfile.gettempdir()))
        I.free = lambda d: 50 * I.GB if os.path.normcase(os.path.abspath(d)) == tmpd else 10
        w4 = I.work_dir(z, near)
        ok("no room beside the game: %TEMP%", os.path.normcase(os.path.dirname(w4)) == tmpd)
        shutil.rmtree(w4)
        I.free = real_free
        I.same_disk = real_same

        # ---- install with move_from
        sd = near
        put(os.path.join(sd, "sider.ini"), '[sider]\nlua.module = "kserv.lua"\n')
        os.makedirs(os.path.join(sd, "modules"), exist_ok=True)
        put(os.path.join(sd, "livecpk", "Boots", "common", "boot.bin"), "old boot")
        put(os.path.join(sd, "livecpk", "Boots", ".modstudio"), "Pack0.zip")     # an older install of it
        top = I.unpack(z, w)
        parts = I.detect(top, "Pack")
        ini = SiderIni.load(os.path.join(sd, "sider.ini"))
        inst = I.Installer(Game(sd), ini, "Pack.zip", move_from=w)
        rec = inst.run(parts)
        lc = os.path.join(sd, "livecpk")
        ok("every file of the zip in the game with its bytes",
           open(os.path.join(lc, "Faces", "common", "face.bin"), "rb").read() == b"face" * 500
           and open(os.path.join(lc, "Faces", "common", "deep", "a.dds"), "rb").read() == b"dds" * 300
           and open(os.path.join(lc, "Boots", "common", "boot.bin"), "rb").read() == b"new boot")
        left = files(w)
        ok("the new files were moved (gone from the unpacked folder): %d moved" % inst.moved,
           inst.moved == 2 and not any(k.endswith(("face.bin", "a.dds")) for k in left))
        ok("the file already in the game was copied over, not moved, the old one kept",
           any(k.endswith("boot.bin") for k in left) and len(rec["replaced"]) == 1)
        crc = "%08x" % zlib.crc32(b"face" * 500)
        ok("a moved file is stamped with the zip's crc32 and listed in the record",
           any(s.endswith(crc) for s in inst.stamps)
           and os.path.join("livecpk", "Faces", "common", "face.bin") in rec["created"])
        shutil.rmtree(w, ignore_errors=True)

        # ---- a move that fails copies; no move_from: copies
        for name in ("Faces", "Boots"):
            shutil.rmtree(os.path.join(lc, name))
        w5 = tempfile.mkdtemp(prefix="fl26_move_w5_")
        parts = I.detect(I.unpack(z, w5), "Pack")

        def no(s, d):
            if os.path.basename(w5).lower() not in str(s).lower():
                return real_replace(s, d)
            raise OSError(17, "not the same device")
        os.replace = no
        inst = I.Installer(Game(sd), SiderIni.load(os.path.join(sd, "sider.ini")), "Pack2.zip", move_from=w5)
        inst.run(parts)
        os.replace = real_replace
        ok("a move that fails is a copy: the files in the game and still in the unpacked folder",
           inst.moved == 0 and os.path.isfile(os.path.join(lc, "Faces", "common", "face.bin"))
           and len(files(w5)) == 3)
        for name in ("Faces", "Boots"):
            shutil.rmtree(os.path.join(lc, name))
        inst = I.Installer(Game(sd), SiderIni.load(os.path.join(sd, "sider.ini")), "Pack3.zip")
        inst.run(parts)
        ok("without move_from nothing is moved", inst.moved == 0 and len(files(w5)) == 3
           and os.path.isfile(os.path.join(lc, "Boots", "common", "boot.bin")))
        shutil.rmtree(w5, ignore_errors=True)

        # ---- unpack: every file with its bytes, the progress to the end
        big = os.path.join(tmp, "Big.zip")
        want = {}
        with zipfile.ZipFile(big, "w", zipfile.ZIP_DEFLATED) as zz:
            zz.writestr("livecpk/Kits/", b"")                       # a folder member
            for i in range(600):
                name = "livecpk/Kits/%02d/sub%d/k%d.bin" % (i % 37, i % 5, i)
                data = os.urandom(50 + i * 7)
                zz.writestr(name, data)
                want[os.path.normpath(name)] = data
        w6 = tempfile.mkdtemp(prefix="fl26_move_w6_")
        said = []
        I.unpack(big, w6, progress=lambda d, n, b: said.append((d, n, b)))
        got = files(w6)
        ok("unpacked: all %d files with their bytes" % len(want),
           got == want)
        ok("the progress told, the last one all members and bytes: %s" % (said[-1:],),
           said and said[-1] == (601, 601, sum(len(v) for v in want.values())))
        ok("the unpacked sums known for keep_yours",
           len(I._UNPACKED[I._sum_key(w6)]) == 600)
        shutil.rmtree(w6, ignore_errors=True)
        bad = os.path.join(tmp, "Bad.zip")
        with zipfile.ZipFile(bad, "w", zipfile.ZIP_STORED) as zz:
            for i in range(20):
                zz.writestr("livecpk/X/%d.bin" % i, b"x" * 10)
        real_unread = I.zip_unreadable
        I.zip_unreadable = lambda ms: None
        with zipfile.ZipFile(bad) as zz:
            names = [m.filename for m in zz.infolist()]
        real_open = zipfile.ZipFile.open

        def broken(self, name, *a, **k):
            n = name.filename if hasattr(name, "filename") else name
            if n == names[7]:
                raise NotImplementedError("That compression method is not supported")
            return real_open(self, name, *a, **k)
        zipfile.ZipFile.open = broken
        w7 = tempfile.mkdtemp(prefix="fl26_move_w7_")
        try:
            I.unpack(bad, w7)
            why = ""
        except ValueError as e:
            why = str(e)
        finally:
            zipfile.ZipFile.open = real_open
            I.zip_unreadable = real_unread
        ok("a method the zip module cannot read, the message, not a crash (%s)" % why[:60],
           bool(why))
        shutil.rmtree(w7, ignore_errors=True)
    finally:
        I.free, I.same_disk, os.replace = real_free, real_same, real_replace
        shutil.rmtree(tmp, ignore_errors=True)
    print("test_install_move: ok (%d)" % T.N)


if __name__ == "__main__":
    main()
