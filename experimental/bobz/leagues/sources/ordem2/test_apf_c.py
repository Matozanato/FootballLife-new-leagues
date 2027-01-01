"""Reproduz a referência de 2026 e o campo projetado da Primera C."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from apf_carreira import EDICAO, IDS, apurar
from abertura import PROJECT, check
from peru import pontos
from pacena import ZIG

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def dados():
    out=[]
    for projetar in (False,True):
        clubes=IDS.copy()
        if projetar:
            r=apurar()
            clubes.pop(r['suspenso'])
            clubes.update(zip(r['acessos'],r['descensos_da_b'].values(),strict=True))
        jogos=[(clubes[a],clubes[b],g1,g2) for _,a,b,g1,g2,*_ in EDICAO['partidas'] if a in clubes and b in clubes]
        stats=pontos(clubes.values(),jogos,{})
        fila=sorted(stats,key=stats.get,reverse=True)
        check(stats[fila[0]][0]>stats[fila[1]][0]>stats[fila[2]][0],'Caso de empate exige outra referência')
        out.extend((len(clubes),*clubes.values(),*(k for j in jogos for k in j),*fila[:2]))
    return out


def testar(fonte,etapa):
    src=etapa/'fonte'
    preparar_fonte(fonte,src)
    exe=etapa/'apf-c.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                    Path(__file__).with_suffix('.c'),'-o',exe,'-lkernel32'],check=True)
    subprocess.run([exe],input=' '.join(map(str,dados())),text=True,cwd=etapa,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/paraguai') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
