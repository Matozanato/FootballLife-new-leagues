"""Confere as seis datas e as fases eliminatórias na fonte composta."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import DIR, PROJECT, ZIG, dia
from copa_peru import EDICAO, chave
from copa_peru_banco import RIDS, faixas
from copa_peru_clubes import IDS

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
        'copa_peru_runtime.h':{
            'static void cperu_listar(uint16_t r,const uint32_t* campo,unsigned n)':
            'grupos_teste(r,campo,n);return;'},
    })
    exe=pasta/'copa-peru.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_copa_peru.c','-o',exe,'-lkernel32'],check=True)
    tabela,_,fases=chave()
    reg={}
    for rid,pares in zip(RIDS,faixas(),strict=True):
        for a,b,*_ in pares:reg[a,b]=reg[b,a]=rid
    entradas=[]
    for _,d,a,b,x,y,_ in EDICAO['cruces']:
        aa,bb=IDS[a],IDS[b]
        entradas.extend((reg[aa,bb],0,dia(d),aa,bb,x,y,0,0))
    for i,fase in enumerate(fases):
        for serie in fase:
            for data,a,b,x,y,p,q,_ in serie:
                entradas.extend((64008,50+i,dia(data),IDS[a],IDS[b],x or 0,y or 0,p or 0,q or 0))
    entradas.extend(IDS[n] for n in tabela)
    entradas.extend(IDS[n] for n in fases[-1][0][0][1:3])
    entradas.extend(IDS[n] for n in ('CEFUT Juliaca FC','Atlético Nacional de Iquitos'))
    for variante in range(2):
        subprocess.run([exe,str(variante)],input=' '.join(map(str,entradas)),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/peru-liga3') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
