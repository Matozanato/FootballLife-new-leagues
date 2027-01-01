"""Repassa a Copa Argentina pela fonte nativa e verifica a inscrição da virada."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import PROJECT, ZIG, dia
from copa_argentina import COPA, DIR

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
    exe=pasta/'copa.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_copa_argentina.c','-o',exe,'-lkernel32'],check=True)
    for v in (0,1):
        entrada=[v]
        for f,partidas in enumerate(COPA['fases']):
            for i,(d,a,b,g,h,p,q,_) in enumerate(partidas):
                r=(1083 if i<16 else 2107) if f==0 else 59
                entrada.extend((r,50+max(0,f-1),dia(d),a,b,
                                int(v==0) if g is None else g,int(v==1) if h is None else h,p or 0,q or 0))
        subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/copa-argentina') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
