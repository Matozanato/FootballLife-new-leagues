"""Exercita os dois desfechos de 2026 e o formato aprovado para 2027."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from futve import DADOS, campeonato
from futve_finais import RIDS, SEMESTRES, configurar, dia
from futve_finais_integrar import DIR, ZIG

PROJECT=DIR.parents[1]
sys.path.insert(0,str(DIR.parent/'ordem2/uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,destino):
    src=destino/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{
            'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'lista(reg,cl,n);return;',
            'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;',
        },
        'futve_finais_runtime.h':{
            'static void ven_elite_cadastrar_grupos(uint16_t rid,const uint32_t* campo)':
            'grupos_test(rid,campo);return;',
        },
    })
    exe=destino/'futve-finais.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                    Path(__file__).with_suffix('.c'),'-o',exe,'-lkernel32'],check=True)
    clubes=list(map(int,DADOS['apertura']['tabela']))
    grade,*_=campeonato(clubes)
    v=[len(grade),*grade,*clubes]
    for s in SEMESTRES:
        for _,d,a,b,x,y in DADOS[s]['jogos']:
            v.extend((228,dia(d),a,b,x,y))
    for rid,(_,_,jogos,_) in zip(RIDS[:2],configurar(),strict=True):
        for _,d,a,b,x,y in jogos:
            v.extend((rid,d,a,b,x,y))
    subprocess.run([exe],input=' '.join(map(str,v)),text=True,cwd=destino,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/venezuela') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
