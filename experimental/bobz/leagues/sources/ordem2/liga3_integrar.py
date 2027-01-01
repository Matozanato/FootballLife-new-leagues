"""Compõe a Liga3 no módulo Brasil e habilita a faixa validada em bancada."""
import argparse
from pathlib import Path
import shutil
import subprocess

from abertura import check
from caliente_integrar import DIR, ZIG
from liga3 import EDICAO, apurar
from liga3_banco import grupos
from liga3_clubes import IDS

PRINCIPAIS={'ADT B':73544,'Alianza Lima B':2287,'Cienciano B':73546,'FBC Melgar B':73553,
            'Sport Boys B':73557,'Sporting Cristal B':2216,'Univ. César Vallejo B':73565,'Universitario B':2215}


def cabecalho():
    def nums(ns):return '{'+','.join(map(str,ns))+'}'
    base=grupos()
    nomes=[[l[0] for l in t] for t in EDICAO['regional']['tabelas']]
    finais=[[t[0],nomes[i^1][1],t[2],nomes[i^1][3]] for i,t in enumerate(nomes)]
    resultados=apurar()
    check(all(set(g)==set(resultados['grupos_finais'][l]) for l,g in zip('ABCD',finais,strict=True)),
          'Cabeças da fase final divergentes')
    s=['static const uint8_t liga3_larguras[]={9,10,9,9};',
       'static const uint32_t liga3_inscritos[4][10]={',
       *('  '+nums(g)+',' for g in base),'};',
       'static const uint32_t liga3_principais[]={'+','.join(str(PRINCIPAIS.get(n,0)) for n in IDS)+'};',
       f"#define LIGA3_CANCELADO_A {IDS['Def. José María Arguedas']}u",
       f"#define LIGA3_CANCELADO_B {IDS['Corazón de León - AR']}u"]
    for fase,gs,letras,limite in (('regional',nomes,'1234',90),('final',finais,'ABCD',12)):
        s.append(f'static const uint8_t liga3_grade_{fase}[4][{limite}][3]={{')
        for g,v in zip(letras,gs,strict=True):
            jogos=[(r,v.index(a),v.index(b)) for r,l,_,a,b,*_ in EDICAO[fase]['partidas'] if l==g]
            check(len(jogos)==len(v)*(len(v)-1),'Grade incompleta '+fase+' '+g)
            s.append('  {'+','.join(nums(j) for j in sorted(jogos))+'},')
        s.append('};')
    s.append('static const uint16_t liga3_datas_quartas[][2]={{328,331},{328,331},{328,332},{328,332}};')
    return '\n'.join((*s,''))


def compor(brasil,join,saida):
    brasil_novo=saida/'brasil'
    join_novo=saida/'join'
    for a,b in ((brasil,brasil_novo),(join,join_novo)):
        shutil.copytree(a,b,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
        shutil.copy2(DIR/'pares_estendidos.h',b/'regulamentos.h')
    shutil.copy2(DIR/'liga3_runtime.h',brasil_novo/'liga3_runtime.h')
    (brasil_novo/'liga3_2026.h').write_text(cabecalho(),'utf8')
    trocas={
        'brasil_regional.h':[
            ('#include "caliente_runtime.h"','#include "caliente_runtime.h"\n#include "liga3_runtime.h"'),
            ('  caliente_tick(year,day);','  caliente_tick(year,day);\n  liga3_tick(year,day);')],
        'fl26swiss.c':[
            ('  if (caliente_proprio((uint16_t)reg) && reg!=caliente_registrando) return 0;',
             '  if (caliente_proprio((uint16_t)reg) && reg!=caliente_registrando) return 0;\n'
             '  if (liga3_proprio((uint16_t)reg) && reg!=liga3_registrando) return 0;')]
    }
    for nome,mudancas in trocas.items():
        path=brasil_novo/nome
        s=path.read_text('utf8')
        for a,b in mudancas:
            check(s.count(a)==1,'Ponto de composição divergente '+a)
            s=s.replace(a,b)
        path.write_text(s,'utf8')
    for pasta,dll,c in ((brasil_novo,'fl26brasil.dll','fl26swiss.c'),(join_novo,'fl26join.dll','fl26join.c')):
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',dll,c,'-lkernel32'],
                       cwd=pasta,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('brasil','join','saida'):
        parser.add_argument(n,type=Path)
    print(compor(*(v.resolve() for v in vars(parser.parse_args()).values())))
