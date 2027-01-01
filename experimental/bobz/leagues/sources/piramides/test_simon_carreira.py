"""Reproduz os registros nacionais e a chave da Simón Bolívar em memória."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from pacena import PROJECT,ZIG
from simon_carreira import ABERTURA,CHAVES,DIR,EDICAO,NACIONAL,QUADRANGULARES,configurar,diretivas

sys.path.insert(0,str(PROJECT/'expansao/ordem2/uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,receita):
    abertura,quadras,nacional=configurar()
    raw=receita.read_bytes()
    linhas=(raw if b'fieldblock 544 ' in raw else diretivas(raw)).decode('utf8').splitlines()
    config=[list(map(int,l.split()[2:])) for l in linhas
            if l.startswith('xline fl26_swiss_brregional ') and int(l.split()[2]) in (*ABERTURA,NACIONAL,223)]
    jogos={reg:[j for d in EDICAO['regionales'][3*k:3*k+3] for j in d['juegos_iniciales']]
           for k,reg in enumerate(ABERTURA)}
    jogos.update({rid:d['juegos_cuadrangular'] for rid,d in zip(QUADRANGULARES,EDICAO['regionales'],strict=True)})
    jogos[NACIONAL]=EDICAO['nacional']['juegos']
    campos=[b[0] for b in abertura]+[[r[0] for r in d['cuadrangular']] for d in EDICAO['regionales']]
    campos.append([r[0] for g in EDICAO['nacional']['grupos'] for r in g])
    entradas=[]
    for grade in [*(b[1] for b in abertura),*(q[0] for q in quadras),nacional[0]]:
        entradas.extend((len(grade),*grade))
    for cfg in config:
        entradas.extend((len(cfg),*cfg))
    for campo in campos:
        entradas.extend((len(campo),*campo))
    for reg,jornadas in jogos.items():
        for _,_,a,b,x,y in jornadas:
            entradas.extend((reg,a,b,x,y))
    for fase in CHAVES['partidas'][:-1]:
        for j in fase:
            entradas.extend(j)
    with TemporaryDirectory(dir=PROJECT/'.work') as tmp:
        t=Path(tmp)
        src=t/'brasil'
        preparar_fonte(fonte,src,{'fl26swiss.c':{
            'static int rec_day(unsigned char* blk, uint16_t id)':'return id<660?dates[id]:-1;'},
            'brasil_engine.h':{'static uint32_t br_registered_team(uint32_t id)':'return id<<14;'}})
        exe=t/'simon.exe'
        subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                        '-I',src,DIR/'test_simon_carreira.c','-o',exe,'-lkernel32'],check=True)
        subprocess.run([exe],input=' '.join(map(str,entradas)),text=True,check=True)


if __name__=='__main__':
    fonte,raiz=map(lambda s:Path(s).resolve(strict=True),sys.argv[1:])
    testar(fonte,raiz/'SiderAddons/modules/fl26world.txt')
