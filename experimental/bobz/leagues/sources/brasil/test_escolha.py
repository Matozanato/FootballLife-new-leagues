"""Confere as duas vagas nos consumidores esportivos da mesma composição."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from test_adesoes import DIR,ROOT,ZIG
def testar(src,lib,dest):
    s=(src/'fl26join.c').read_text('utf8')
    a=s.index('static int br_next_cup(HMODULE layer, unsigned year)\n{')
    b=s.index('static int br_next_regional_states',a)
    piece=s[a:b].replace('static int br_next_cup(','static int sp_test_cup(').replace('GetProcAddress(','test_export(')
    piece=piece.replace('cal_list(br_top, clubs)','test_list(br_top, clubs)').replace('!find_record(br_fed_selective[j])','0')
    (dest/'sp_cup_test.h').write_text(piece,'utf8')
    shutil.copyfile(lib,dest/'fl26brasil.dll')
    exe=dest/'escolha.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src.resolve(),
                    '-I',dest,DIR/'test_escolha.c','-o',exe,'-lkernel32'],check=True)
    subprocess.run([exe,'fl26brasil.dll'],cwd=dest,check=True)
if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=ROOT/'.work/ordem2-brasil') as d:testar(Path(sys.argv[1]),Path(sys.argv[2]),Path(d))
