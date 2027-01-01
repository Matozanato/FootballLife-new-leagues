"""Verifica o campo renovado no tick real, com as quatro classificações e gravação simuladas."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

DIR=Path(__file__).resolve().parent
ROOT=DIR.parents[1]
ZIG=ROOT/'.work/zig-0.15.2/ziglang/zig.exe'

def testar(src,dest,mundo):
    src=Path(src)
    dest=Path(dest)
    pasta=dest/'src'
    shutil.copytree(src,pasta,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    p=pasta/'adesoes.h'
    s=p.read_text('utf8')
    s='''static unsigned char* test_rec(unsigned);
static int test_order(unsigned,unsigned,uint32_t*,int);
static int test_last(unsigned,unsigned,uint32_t*,int);
static void test_list(uint16_t,const uint32_t*,unsigned);
static int nmatches;
'''+s.replace('get_rec(72)','test_rec(72)').replace('br_reg_matches(72,year,0)','nmatches')
    s=s.replace('fl26_swiss_brstate_order(regs[i],','test_order(regs[i],').replace('fl26_swiss_brstate_group_last(12,','test_last(12,')
    s=s.replace('br_registered_team(groups[g][j])','(groups[g][j]<<14)')
    a=s.index('    orc_list(72,handles,n);')
    b=s.index('sp_entering=0;',a)
    p.write_text(s[:a]+'    test_list(72,handles,n);'+s[b:],'utf8')
    exe=dest/'teste.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',pasta,DIR/'test_adesoes.c','-o',exe,'-lkernel32'],check=True)
    entrada=[]
    for t in ('brgrid','brregional'):
        l,=[l for l in mundo.read_text('utf8').splitlines() if l.startswith(f'xline fl26_swiss_{t} 72 ')]
        v=[int(x) for x in l.split()[2:]]
        entrada.extend((len(v),*v))
    subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True)
if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=ROOT/'.work/ordem2-brasil') as d:testar(Path(sys.argv[1]),d,Path(sys.argv[2]))
