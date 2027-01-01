"""Compile o teste de janela da Sul-Americana antes e depois do patch de fonte."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def verificar(nativo, zig, bancada):
    with tempfile.TemporaryDirectory(dir=bancada) as temp:
        b = Path(temp)
        for n in ("fl26swiss.c", "test_access_lift.c", "fl26layout.h", "fl26savedir.h",
                  "fl26swiss_table.h", "fl26swiss_draw.h"):
            shutil.copyfile(nativo/n, b/n)
        for modificado in (False, True):
            flags = []
            if modificado:
                r = subprocess.run(["git", "apply", "--no-index", "-p3", str(HERE/"147-repescagem.patch")],
                                   cwd=b, capture_output=True, text=True)
                if r.returncode:
                    raise RuntimeError(r.stderr)
                flags.append("-DFL27_POKO_EDITION_TEST")
            exe = b/"teste.exe"
            subprocess.run([str(zig),"cc","-O2","-fno-sanitize=undefined","-w",*flags,"-I",str(b),
                            str(HERE/"test_147.c"),"-o",str(exe)], check=True)
            r = subprocess.run([str(exe)], capture_output=True, text=True)
            print(r.stdout, end="")
            if r.returncode != int(not modificado):
                raise ValueError("retorno do teste inesperado")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("nativo", "zig", "bancada"):
        p.add_argument(arg, type=lambda v: Path(v).resolve())
    a = p.parse_args()
    verificar(a.nativo, a.zig, a.bancada)
