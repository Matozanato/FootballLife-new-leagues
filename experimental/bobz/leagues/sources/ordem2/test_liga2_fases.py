"""Reproduz as tabelas e eliminatórias da Liga2 sobre a fonte da DLL."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from liga2_carreira import EDICAO,IDS,PROJECT,RID,configurar
from liga2_fases import CHAVE,FASES,ORIGEM,ROTULOS,configurar as finais

sys.path.insert(0,str(ORIGEM/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte):
    grupos,grade,_,_,_=configurar()
    linhas,_,_=finais()
    regras=[l for l in linhas if l.startswith('xline fl26_swiss_brregional ')]
    chave=list(map(int,regras[0].split()[2:]))
    entradas=[len(grade),*grade,len(chave),*chave,*sum(grupos,[])]
    for rotulo in ROTULOS:
        entradas.extend(IDS[r[0]] for r in EDICAO['tabelas']['Grupo '+rotulo])
    fases={'Grupo 1':RID,'Grupo 2':RID,**{'Grupo '+n:r for n,r in zip(ROTULOS,FASES,strict=True)}}
    for j in EDICAO['jogos']:
        if j['fase'] in fases:
            entradas.extend((fases[j['fase']],*map(IDS.get,j['clubes']),*j['gols']))
    for fase in ('Semifinal ida','Semifinal vuelta'):
        for j in EDICAO['jogos']:
            if j['fase']==fase:
                entradas.extend((*map(IDS.get,j['clubes']),*j['gols']))
    with TemporaryDirectory(dir=PROJECT/'.work') as tmp:
        pasta=Path(tmp)
        src=pasta/'brasil'
        preparar_fonte(fonte,src,{'fl26swiss.c':{
            'static int rec_day(unsigned char* blk, uint16_t id)':'return id<211?dates[id]:-1;'}})
        exe=pasta/'liga2.exe'
        zig=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
        subprocess.run([zig,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                        '-I',src,ORIGEM/'test_liga2_fases.c','-o',exe,'-lkernel32'],check=True)
        subprocess.run([exe],input=' '.join(map(str,entradas)),text=True,check=True)


if __name__=='__main__':
    testar(Path(sys.argv[1]).resolve(strict=True))
