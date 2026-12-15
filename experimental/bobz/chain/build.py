"""Build against the pinned FL Mod Studio source. No game input."""
import argparse
import hashlib
from pathlib import Path
import subprocess

PIN = '7189e862338248c8d3a18011d640317cb21ca581'
here = Path(__file__).resolve().parent
p = argparse.ArgumentParser(description=__doc__)
for name in ('studio', 'zig', 'output'):
    p.add_argument(name, type=lambda x: Path(x).resolve())
p.add_argument("--studio050", action="store_true")
args = p.parse_args()
patch = here/"chain.patch"
if args.studio050:
    PIN = "c0b8844463ea6c64b86bb08c20e335d2a6db030b"
    patch = here.parent/"studio050/chain.patch"
out = args.output
if out.is_relative_to(here.parent) or out.is_relative_to(args.studio):
    p.error('Choose a fresh output directory outside the source trees')
if subprocess.check_output([args.zig, 'version']).strip() != b'0.16.0':
    p.error('Expected Zig 0.16.0')
out.mkdir()


def run(*cmd):
    subprocess.run(cmd, cwd=out, check=True)


for name in ('fl26chain.c', 'fl26layout.h'):
    blob = subprocess.check_output(['git', '-C', args.studio, 'show', PIN + ':tools/native/' + name])
    (out/name).write_bytes(blob.replace(b'\r\n', b'\n'))
for name in ('ascenso_chain.h', 'ascenso_chain_movimentos.h', 'test_chain.c'):
    (out/name).write_bytes((here/name).read_bytes())
run('git', 'init', '--quiet')
run('git', '-c', 'core.autocrlf=false', 'apply', '--unidiff-zero', patch)
zig = [args.zig, 'cc', '-target', 'x86_64-windows-gnu']
run(*zig, '-shared', '-O2', '-s', '-o', 'fl26chain.dll', 'fl26chain.c', '-lkernel32')
print('SHA256', hashlib.sha256((out/'fl26chain.dll').read_bytes()).hexdigest(), flush=True)
src = (out/'fl26chain.c').read_text(encoding='utf8')
moves = (out/'ascenso_chain_movimentos.h').read_text(encoding='utf8')
a = src.index('static int same_club(uint32_t a, uint32_t c)\n{')
b = src.index('\n', src.index('static int in_list(', a))
c = src.index('static void poff_total(')
d = src.index('\n}', c) + 2
(out/'test_rules.h').write_text(src[a:b] + '\n' + moves.split('static void ch_chain_apply')[0] + src[c:d], encoding='utf8')
run(*zig, '-O1', 'test_chain.c', '-o', 'test_chain.exe')
run(out/'test_chain.exe')

if args.studio050:
    first = src.index('#define MAX_LPOFF')
    last = src.index('\n', src.index('static lpoff_t g_lpoff', first))
    start = src.index('static int same_id(', last)
    end = src.index('\n}', src.index('static int lpoff_apply(', start)) + 2
    (out/'playoff.h').write_text(src[first:last] + '\n' + src[start:end], encoding='utf8')
    (out/'test_playoff.c').write_bytes((here.parent/'studio050/test_playoff.c').read_bytes())
    run(*zig, '-O1', 'test_playoff.c', '-o', 'test_playoff.exe')
    run(out/'test_playoff.exe')
