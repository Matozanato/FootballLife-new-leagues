"""Build FL26Perf in a new private directory. Never installs the result."""
import hashlib
from pathlib import Path
import re
import subprocess
import argparse

EXPECTED = {
    'game': 'b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b',
    'sider': '44be1f504cc72cb3d536ddf94b7a4428a2368f39e2046f3f1fe02f2d4dff402a',
    'swiss': '0171d2df40a3f4193653f0857b11317533d6e69226aecec45950385db5a133c1',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in [*EXPECTED, 'zig', 'out']:
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    out = args.out.resolve()
    if out.is_relative_to(here.parent):
        parser.error('Choose a fresh directory outside this repository')
    inputs = {}
    for name, digest in EXPECTED.items():
        data = getattr(args, name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            parser.error('Unsupported input: ' + name)
        inputs[name] = data

    def expand(match):
        kind, name, offset, mask = match.groups()
        buf = inputs[name][int(offset):int(offset) + len(mask)]
        if len(buf) != len(mask):
            raise ValueError('Invalid range')
        if kind == 'arr':
            return ','.join(map(str, buf))
        if kind == 'esc':
            return ''.join('\\x%02x' % b for b in buf)
        return '"' + ' '.join('??' if c == 'x' else '%02x' % b for c, b in zip(mask, buf)) + '"'

    template = (here / 'fl26perf.c.in').read_text(encoding='utf8')
    code, count = re.subn(r'@(arr|str|esc)_(game|swiss|sider)_(\d+)_([bx]+)@', expand, template)
    if count != 57 or '@' in code:
        parser.error('Incomplete template')
    out.mkdir()
    (out / 'fl26perf.c').write_text(code, encoding='utf8')
    (out / 'test_perf.c').write_bytes((here / 'test_perf.c').read_bytes())
    cc = [str(args.zig.resolve()), 'cc', '-target', 'x86_64-windows-gnu', '-O2', '-s']
    subprocess.run(cc + ['-shared', 'fl26perf.c', '-o', 'fl26perf.dll', '-lkernel32'], cwd=out, check=True)
    subprocess.run(cc + ['test_perf.c', '-o', 'test_perf.exe', '-lkernel32'], cwd=out, check=True)
    subprocess.run([str(out / 'test_perf.exe')], cwd=out, check=True)


if __name__ == '__main__':
    main()
