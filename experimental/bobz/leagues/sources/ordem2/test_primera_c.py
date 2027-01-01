"""Releitura da fase regular e dos cruzamentos da Primera C na fonte nativa."""
from collections import defaultdict
from datetime import date
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT, check
from primera_c_carreira import configurar
from primera_c_clubes import DIR,EDICAO,IDS

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte):
    grupos,grade,_,regulamento,_=configurar(False)
    banco=[len(grade),*grade,len(regulamento),*regulamento,*grupos[0],*grupos[1]]
    for _,d,a,b,x,y,_ in EDICAO['partidas']:
        banco.extend(((date.fromisoformat(d)-date(2026,1,1)).days,IDS[a],IDS[b],x,y))
    etapas=defaultdict(list)
    for j in EDICAO['eliminatorias']:
        if 1074 in j[2:4] or any(t not in IDS for t in j[2:4]) or set(j[2:4])=={243,346}:
            continue
        etapas[(j[0]-33)//2].append(j)
    check([len(etapas[k]) for k in range(3)]==[14,6,4],'Campos eliminatórios divergentes')
    for k in range(3):
        avanços={t for j in etapas[k+1] for t in j[2:4]}
        for n,_,a,b,x,y,_ in etapas[k]:
            vencedor=0
            if n%2==0 and len({a,b}&avanços)==1:
                vencedor=next(iter({a,b}&avanços))
            banco.extend((50+k,IDS[a],IDS[b],x or 0,y or 0,IDS.get(vencedor,0)))
    banco.append(IDS[290])
    with TemporaryDirectory(dir=PROJECT/'.work') as t:
        local=Path(t)
        src=local/'brasil'
        preparar_fonte(fonte,src,{'fl26swiss.c':{
            'static int rec_day(unsigned char* blk, uint16_t id)':'return id<490?dates[id]:-1;'}})
        zig=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
        exe=local/'primera-c.exe'
        subprocess.run([zig,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                        '-I',src,DIR/'test_primera_c.c','-o',exe,'-lkernel32'],check=True)
        subprocess.run([exe],input=' '.join(map(str,banco)),text=True,check=True)


if __name__=='__main__':
    testar(Path(sys.argv[1]).resolve(strict=True))
