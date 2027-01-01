"""Verifica dois caminhos esportivos, o promedio e a troca A–B em janeiro."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from colombia_ascenso import EDICAO, LIGAS, apurar, ordem_acesso
from test_copa_colombia import DIR, PROJECT, ZIG, dia, preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':
            'return cadastrar(reg,kind,cl,n,dates);'},
        'colombia_ascenso_runtime.h':{
            'static void cotorneo_listar(uint16_t reg,const uint32_t* times)':'montar_quadrangular(reg,times);return;'},
    })
    exe=pasta/'ascenso-colombia.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-DCOTORNEO_REPLAY','-I',src,'-I',DIR,DIR/'test_copa_colombia.c','-o',exe,'-lkernel32'],check=True)
    anual=apurar()['classificacao_b']
    assert ordem_acesso(anual[2],anual[2],anual)=={'direto':[anual[2]],'repescagem':anual[:2]}
    assert ordem_acesso(anual[0],anual[1],anual)=={'direto':anual[:2]}
    for variante in range(2):
        nums=[variante]
        for nivel in ('A1','A2','B1'):nums.extend(x[0] for x in reversed(LIGAS[nivel]['tabela']))
        for k,rid in zip(('A1','A2','B1','B2'),(168,169,340,340),strict=True):
            for r,d,a,b,x,y in LIGAS[k]['jogos']:nums.extend((rid,0,dia(d),a,b,x,y,0,0,r))
        finais=[]
        for i,k in enumerate(('B1','B2')):
            for g in EDICAO[k]['grupos']:
                for r,d,a,b,x,y in g['jogos']:nums.extend((1364+1024*i,0,dia(d),a,b,x,y,0,0,r))
            finais.extend((50+i,j) for j in EDICAO[k]['final'])
        k,m=finais[-1];finais[-1]=(k,[*m[:3],0,3 if variante else 0,0,0])
        if variante:
            finais.extend(((52,['2026-12-04',73466,71673,1,0,0,0]),
                           (52,['2026-12-09',71673,73466,2,0,0,0]),
                           (54,['2026-12-16',73466,73468,0,1,0,0]),
                           (54,['2026-12-21',73468,73466,1,0,0,0])))
        else:
            finais.extend(((54,['2026-12-04',71673,73474,2,0,0,0]),
                           (54,['2026-12-09',73474,71673,1,0,0,0])))
        for k,(d,*m) in finais:nums.extend((3412,k,dia(d),*m,0))
        subprocess.run([exe],input=' '.join(map(str,nums)),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/copa-colombia') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
