"""Testa as fases nativas da Liga3 com placares publicados e dois desfechos."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import DIR, PROJECT, ZIG, dia
from liga3 import EDICAO, apurar
from liga3_banco import REGIONAIS, FINAIS
from liga3_clubes import IDS

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{
            'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'lista(reg,cl,n);return;',
            'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':
            'return cadastrar(reg,kind,cl,n,dates);'},
        'liga3_runtime.h':{
            'static void liga3_listar(uint16_t rid,const uint32_t* campo,unsigned n)':
            'liga3_grupos_teste(rid,campo,n);return;'},
    })
    exe=pasta/'liga3.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_liga3.c','-o',exe,'-lkernel32'],check=True)
    entradas=[]
    for fase,letras,rids in (('regional','1234',REGIONAIS),('final','ABCD',FINAIS)):
        for rodada,z,d,a,b,x,y,*_ in EDICAO[fase]['partidas']:
            rid=rids[letras.index(z)]
            data=dia(d) if d else 149+7*(rodada-1)
            entradas.extend((rid,rodada,data,IDS[a],IDS[b],255 if x is None else x,255 if y is None else y))
    resultado=apurar()
    for (a,b),(x,y) in zip(resultado['quartas_mando_de_ida'],((0,0),(2,1),(1,0),(3,2)),strict=True):
        entradas.extend((IDS[a],IDS[b],x,y))
    entradas.extend(IDS[n] for n in resultado['descensos'])
    for variante in range(2):
        subprocess.run([exe,str(variante)],input=' '.join(map(str,entradas)),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/peru-liga3') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
