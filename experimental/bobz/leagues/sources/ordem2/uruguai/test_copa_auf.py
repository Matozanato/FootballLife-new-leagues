"""Reproduz o calendário, as duas classificatórias e a copa no módulo integrado."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from copa_auf import DIR, EDICAO
from caliente_integrar import PROJECT, ZIG, dia
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':
            'return cadastrar(reg,kind,cl,n,dates);'},
        'copa_auf_runtime.h':{'static void aucup_listar(const uint32_t* times)':'montar_grupos(times);return;'},
    })
    exe=pasta/'copa-auf.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_copa_auf.c','-o',exe,'-lkernel32'],check=True)
    for v in range(2):
        numeros=[v]
        for g in EDICAO['grupos']:
            for rodada,d,a,b,x,y,*_ in g['jogos']:numeros.extend((1568,0,dia(d),a,b,x,y,0,0,rodada))
        for fase,(rid,k) in zip(EDICAO['chaves'],((2592,50),(3616,50),(544,50),(544,51),(544,52),(544,53)),strict=True):
            for d,a,b,x,y,p,q,*_ in EDICAO['chaves'][fase]:
                if x is None:x,y=1,0
                numeros.extend((rid,k,dia(d),a,b,x,y,p,q,0))
        numeros.extend((544,54,dia(EDICAO['final_prevista']),1262,73581,1,1,4-v,3+v,0))
        subprocess.run([exe],input=' '.join(map(str,numeros)),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/copa-auf') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
