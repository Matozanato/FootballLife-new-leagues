"""Confere as quatro chaves da Liga1 com 306 partidas em cada cenário."""
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import DIR, PROJECT, ZIG
from peru import DADOS, chaves, confrontos, fechar, pontos, tabelas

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
    })
    exe=pasta/'liga1.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_liga1.c','-o',exe,'-lkernel32'],check=True)
    clubes=list(DADOS['ids'].values())
    grade=confrontos()
    disciplina=dict.fromkeys(clubes,0)
    for seed in (0,5,9,11):
        rnd=Random(seed)
        entradas=[];jogos=[]
        for r,rodada in enumerate(grade,1):
            for a,b in rodada:
                x,y=rnd.randrange(5),rnd.randrange(5)
                entradas.extend((r,a,b,x,y))
                jogos.append((a,b,x,y))
        etapas=[{'jogos':jogos[i:i+153],'ajustes':{},'disciplina':disciplina,'sorteio':[]} for i in (0,153)]
        a,b=tabelas(clubes,etapas)
        t=pontos(clubes,jogos,{})
        anual=sorted(t,key=t.get,reverse=True)
        tipo,semis,diretos=chaves(a[0],b[0],anual)
        finais=sorted([*diretos,*(j[1] for j in semis)],key=anual.index,reverse=True)
        def placar(p):
            return {'jogos':[[p[0],p[1],0,1],[p[1],p[0],2,0]]}
        resultado=fechar(clubes,etapas,[],list(map(placar,semis)),placar(finais))
        entradas.extend((len(semis),a[0] if tipo=='vice' else 0))
        for duelo in (*semis,finais):entradas.extend(duelo)
        entradas.extend(resultado['ordem_final'])
        subprocess.run([exe],input=' '.join(map(str,entradas)),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/peru-liga3') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
