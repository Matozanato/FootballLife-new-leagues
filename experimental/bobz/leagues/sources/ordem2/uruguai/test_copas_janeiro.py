"""Confere o quadro real de 2026 e o uso de uma única decisão quando os finalistas coincidem."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from primera_auf import DIR, EDICAO
from caliente_integrar import PROJECT, ZIG, dia
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':'return cadastrar(reg,kind,cl,n,dates);'},
    })
    exe=pasta/'copas-janeiro.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_copas_janeiro.c','-o',exe,'-lkernel32'],check=True)
    for duplicada in (0,1):
        v=[duplicada]
        for fase,d,a,b,x,y,p,q,*_ in EDICAO['jogos']['copa_liga']:
            if duplicada and fase==3:
                x,y,p,q=1,0,0,0
            v.extend((64122,fase+50,dia(d),a,b,x,y,p,q))
        _,d,a,b,x,y,p,q,*_=EDICAO['jogos']['supercopa'][0]
        v.extend((545,54,dia(d),a,b,x,y,p,q))
        subprocess.run([exe],input=' '.join(map(str,v)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/primera-auf') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
