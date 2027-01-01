"""Reexecuta a Honor e as alternativas da Supercopa no código compilado."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from apf_honor_integrar import DIR, EDICAO, PROJECT, ZIG, dia, grade

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':'return cadastrar(reg,kind,cl,n,dates);'},
    })
    exe=pasta/'paraguai.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_apf_honor.c','-o',exe,'-lkernel32'],check=True)
    g,_,_=grade()
    entrada=[len(g),*g,*sorted(EDICAO['clubes'].values())]
    for _,a,b,d,x,y in EDICAO['partidas']:
        entrada.extend((a,b,dia(d),255 if x is None else x,255 if y is None else y))
    subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/paraguai') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
