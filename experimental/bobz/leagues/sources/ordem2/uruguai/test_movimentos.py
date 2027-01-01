"""Testa o corpo da troca de inscrições contra registros da mesma estrutura."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from test_nativo import DIR,PROJECT,ZIG

def testar(src,dest):
    text=(src/'fl26join.c').read_text('utf8')
    def pegar(inicio,fim):
        i=text.index(inicio)
        return text[i:text.index(fim,i)]
    trechos=pegar('static int cal_whole(','#ifndef FL26_JOIN_TEST')+pegar('static void cal_exchange(const uint16_t* closed, int nclosed)\n{','\n#else')
    if 'fl26_join_auf_licencas' in text:
        lic=pegar('typedef struct { uint16_t year; uint32_t entrant, withdrawal; }','static int cal_exchanged')
        trechos='#define COM_LICENCAS 1\n'+lic+trechos
    (dest/'auf_exchange.h').write_text(trechos,'utf8')
    exe=dest/'movimentos.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',dest,DIR/'test_movimentos.c','-o',exe],check=True)
    subprocess.run([exe],check=True)

if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-auf') as d:testar(Path(sys.argv[1]),Path(d))
