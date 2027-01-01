"""Confere a série oficial de 2026 e o mandato para campeão duplicado."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from colombia_ascenso import LIGAS, acumular, campanha
from test_copa_colombia import DIR, PROJECT, ZIG, dia, preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':
            'return cadastrar(reg,kind,cl,n,dates);'},
    })
    exe=pasta/'superliga-colombia.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-DCOLSUPER_REPLAY','-I',src,DIR/'test_copa_colombia.c','-o',exe,'-lkernel32'],check=True)
    ligaf=json.loads((DIR.parent/'conmebol/betplay_finais_2026.json').read_bytes())
    for variante in range(2):
        etapas={r:LIGAS[r]['jogos'] for r in ('A1','A2')}
        nums=[];todos=[]
        for rid,seq in zip((168,169),etapas.values(),strict=True):
            for r,d,a,b,x,y in seq:nums.extend((rid,0,dia(d),a,b,x,y,0,0,r))
            todos.extend(j[1:] for j in seq)
        for k,d,a,b,x,y,p,q in ligaf['apertura']:
            if k=='finals':continue
            nums.extend((160,51 if k=='quarterfinals' else 52,dia(d),a,b,x,y,p,q,0))
            todos.append([d,a,b,x,y])
        for r,d,a,b,x,y in ligaf['cuadrangulares']:
            d=d or f'2026-12-{3+r:02d}'
            x,y=(x,y) if x is not None else (1,0)
            nums.extend((1193,0,dia(d),a,b,x,y,0,0,r));todos.append([d,a,b,x,y])
        for rid,d,a,b,x,y in ((160,'2026-06-02',2285,2193,3,0),(160,'2026-06-08',2193,2285,4 if variante else 1,0),
                              (161,'2026-12-13',1257,2193,0,2),(161,'2026-12-16',2193,1257,1,0)):
            nums.extend((rid,53,dia(d),a,b,x,y,0,0,0));todos.append([d,a,b,x,y])
        a=acumular([x[0] for x in LIGAS['A1']['tabela']],todos)
        ordem=sorted(a,key=lambda i:campanha(a[i]),reverse=True)
        segundo=next(i for i in ordem if i!=2193) if variante else 2285
        campo=sorted((2193,segundo),key=ordem.index,reverse=True)
        inicio=[variante,*campo]
        for g in ('A1','A2'):inicio.extend(x[0] for x in reversed(LIGAS[g]['tabela']))
        subprocess.run([exe],input=' '.join(map(str,(*inicio,*nums))),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/copa-colombia') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
