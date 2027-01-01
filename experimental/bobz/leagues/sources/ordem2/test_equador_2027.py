"""Confere a apuração do título e da virada de 2027 com os clubes da LigaPro."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import PROJECT, ZIG
from equador import EDICAO

DIR=Path(__file__).resolve().parent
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
    exe=pasta/'equador.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_equador_2027.c','-o',exe,'-lkernel32'],check=True)
    times=sorted({a for _,a,*_ in EDICAO['fase_regular_a']})
    assert len(times)==16
    for v in (0,1):subprocess.run([exe],input=' '.join(map(str,[v,*times])),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/equador-2027') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
