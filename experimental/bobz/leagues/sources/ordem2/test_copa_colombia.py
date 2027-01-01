"""Reproduz os resultados publicados e duas finais possíveis no módulo composto."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import DIR, PROJECT, ZIG, dia
from copa_colombia import EDICAO, LIGAS
from copa_colombia_integrar import chaves

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':
            'return cadastrar(reg,kind,cl,n,dates);'},
        'copa_colombia_runtime.h':{'static void betcup_lista(const uint32_t* t)':'montar_grupos(t);return;'},
    })
    exe=pasta/'copa-colombia.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_copa_colombia.c','-o',exe,'-lkernel32'],check=True)
    pre,o,q,s,f=chaves()
    for variante in range(2):
        nums=[variante]
        for l in ('A1','B1'):
            nums.extend(x[0] for x in reversed(LIGAS[l]['tabela']))
        for seq,rid in ((LIGAS['A1']['jogos'],168),(LIGAS['B1']['jogos'],340)):
            for r,d,a,b,x,y in seq:nums.extend((rid,0,dia(d),a,b,x,y,0,0,r))
        for bloco in EDICAO['grupos'].values():
            for r,d,a,b,x,y in bloco['jogos']:nums.extend((1150,0,dia(d),a,b,x,y,0,0,r))
        fase=[(2174,50 if i<7 else 51,j) for i,l in enumerate(pre) for j in l]
        fase.extend((3198 if i<7 else 4222,50,j) for i,j in enumerate(o))
        fase.extend((126,51,j) for j in q)
        fase.extend((126,52,j) for l in s for j in l)
        fase.extend((126,54,[d,a,b,1,1,*([0,0] if i==0 else [4-variante,3+variante])])
                    for i,(d,a,b,*_) in enumerate(f))
        for rid,k,(d,*m) in fase:nums.extend((rid,k,dia(d),*m,0))
        subprocess.run([exe],input=' '.join(map(str,nums)),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/copa-colombia') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
