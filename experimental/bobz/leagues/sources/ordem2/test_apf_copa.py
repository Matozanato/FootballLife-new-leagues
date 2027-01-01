"""Reproduz os mandos, os resultados e a abertura seguinte na fonte da DLL."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from apf_copa_chave import NORMAL, ZIG, jogos, normalizar
from abertura import PROJECT

sys.path.insert(0,str(Path(__file__).with_name('uruguai')))
from test_nativo import preparar_fonte


def testar(fonte,destino):
    src=destino/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{
            'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'lista(reg,cl,n);return;',
            'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;',
            'static void state_store(void)':'',
            'static void state_sync(void)':'',
        },
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':'return cadastrar(reg,kind,cl,n,dates);'},
        'apf_copa_runtime.h':{
            'static void apf_copa_tri_abertura(const apf_copa_tri_t* tri,int ano,const uint32_t* cl)':
            'triangular_test(tri->rid,ano,cl,tri->pares);return;'},
    })
    exe=destino/'copa-paraguai.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                    Path(__file__).with_suffix('.c'),'-o',exe,'-lkernel32'],check=True)
    etapas,tris=jogos()
    nums=[]
    for rid,kind,datas,_,partidas in etapas+tris:
        for dia,(a,b,ga,gb,_,pa,pb,*_) in zip(datas,partidas,strict=True):
            nums.extend((rid,kind,dia,NORMAL[normalizar(a)],NORMAL[normalizar(b)],ga or 0,gb or 0,pa or 0,pb or 0))
    nums.extend(NORMAL[normalizar(n)] for n in etapas[-1][-1][0][:2])
    for variante in range(2):
        caso=destino/str(variante)
        caso.mkdir()
        rel=subprocess.run([exe,str(variante)],input=' '.join(map(str,nums)),text=True,encoding='utf8',
                           stdout=subprocess.PIPE,cwd=caso,check=True).stdout
        print(rel,end='')
        campeao27,=[l.split()[1] for l in rel.splitlines() if l.startswith('campeao27 ')]
        for ano,tid in ((2027,nums[-2+variante]),(2028,campeao27)):
            subprocess.run([exe,'recarga',str(ano),str(tid)],cwd=caso,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/paraguai') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
