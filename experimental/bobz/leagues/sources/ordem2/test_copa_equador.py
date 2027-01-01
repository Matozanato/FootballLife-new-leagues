"""Reexecuta a chave de 51 participantes e a inscrição para a Supercopa."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import PROJECT, ZIG, dia
from copa_equador import DIR, EDICAO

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
                    '-I',src,DIR/'test_copa_equador.c','-o',exe,'-lkernel32'],check=True)
    for v in (0,1):
        entrada=[v]
        for f,jogos in enumerate(EDICAO['fases']):
            r=(1563,1563,2587,539,539,539,539,539)[f]
            k=(50,51,50,50,51,52,53,54)[f]
            for d,a,b,g,h,p,q,*_ in jogos:
                if g is None:g,h=int(v==0),int(v==1)
                entrada.extend((r,k,dia(d),a,b,g,h,p,q))
        entrada.extend((540,54,132,73479,2659,0,3,0,0))
        subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/equador-2027') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
