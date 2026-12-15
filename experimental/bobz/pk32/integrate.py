"""Private Studio 0.5.0 source build. No installation or process access."""
import argparse
import hashlib
from pathlib import Path
import subprocess

DIGEST = 'ff5abc25bb5f6513cd2b3aeace3a5525d75732e581ee51b1c26d6573bd44777b'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'zig', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    data = args.source.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(data).hexdigest() != DIGEST:
        parser.error('Expected the original Studio 0.5.0 fl26match.c')
    here = Path(__file__).resolve().parent
    out = args.output.resolve()
    if out.is_relative_to(here.parent):
        parser.error('Choose a fresh directory outside the repository')
    lines = data.splitlines(keepends=True)
    lines[1132] += b'  g_player_cap = g_pl_cap;\n'
    lines[961] += b"""  if (w == 0xffffu) {
    uint8_t *exact = lookup_overflow_player(arr, id);
    if (exact) return exact;
  }
"""
    lines.insert(957, b'#include "pk32_lookup.h"\n_Static_assert(PLAYER_STRIDE == PL_REC, "Unexpected stride");\n')
    out.mkdir()
    (out / 'match_pk32.c').write_bytes(b''.join(lines))
    for name in ('pk32_lookup.h', 'test_integrated.c'):
        (out / name).write_bytes((here / name).read_bytes())
    cc = [str(args.zig.resolve()), 'cc', '-O2', '-target', 'x86_64-windows-gnu']
    subprocess.run(cc + ['test_integrated.c', '-o', 'test_integrated.exe'], cwd=out, check=True)
    subprocess.run([str(out / 'test_integrated.exe')], cwd=out, check=True)
    subprocess.run(cc + ['-shared', 'match_pk32.c', '-o', 'fl26match.dll'], cwd=out, check=True)


if __name__ == '__main__':
    main()
