"""Verifica a média, a tabela retida e a troca física B–C."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from apf_bc_virada import DIR, EDICAO, PROJECT, ZIG
from caliente_integrar import dia

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,join,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)datas[id]:-1;',
                       'static int abs_day(void)':'return (year_test-2026)*365+day_test;'},
        'apf_primera_c.h':{'static int apf_c_classificar(int ano,uint32_t* ret,unsigned cap)':
                          'if (cap>=2) {ret[0]=77725;ret[1]=77726;return 2;}'},
    })
    exe=pasta/'apf-bc.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,'-I',join,DIR/'test_apf_bc.c','-o',exe,'-lkernel32'],check=True)
    b=EDICAO['b'];entrada=b['campo'].copy()
    for _,a,c,d,x,y in b['jogos']:entrada.extend((a,c,dia(d),x,y))
    subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/paraguai') as tmp:
        testar(*(Path(x).resolve(strict=True) for x in sys.argv[1:]),Path(tmp))
