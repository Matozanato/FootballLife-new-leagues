"""Confere dois semestres históricos e o escritor das duas grades seguintes."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import PROJECT, ZIG, dia
from liga_profesional import DIR, EDICAO, ZONAS, conferir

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
    exe=pasta/'lpf.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_liga_profesional.c','-o',exe,'-lkernel32'],check=True)
    hist=list(ZONAS)
    for v in (0,1):
        entrada=[v,*hist]
        for s,chave in enumerate(('apertura','clausura')):
            for r,d,a,b,g,h in EDICAO[chave]:
                entrada.extend((r+s*16,dia(d),a,b,g,h))
        for s,fases in enumerate(EDICAO['playoffs']):
            for f,jogos in enumerate(fases):
                for d,a,b,g,h,p,q in jogos:
                    if g is None:g,h=int(v==0),int(v==1)
                    entrada.extend((s,f,dia(d),a,b,g,h,p,q))
        subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    print(conferir())
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/lpf') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
