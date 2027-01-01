"""Reaproveita o CID 441 e compõe as duas fases da Copa Caliente."""
import argparse
from datetime import date
from pathlib import Path
import shutil
import subprocess
import sys

from abertura import PROJECT, check
from caliente import EDICAO, IDS, ID_RANK, apurar, vencedor

sys.path.insert(0,str(PROJECT/'expansao/piramides'))
from pacena import ZIG

DIR=Path(__file__).resolve().parent
CID=441
RIDS=(1567,2591)


def dia(d):
    return (date.fromisoformat(d)-date(2026,1,1)).days


def fases():
    r=apurar()
    c=EDICAO['chaves']
    def jogo(i,j,etapa):
        return next(g for g in c[etapa] if {i,j}==set(g[1:3]))
    o=[jogo(i,j,'oitavas') for i,j in r['oitavas']]
    aprovados=[vencedor(j) for j in o]
    q=[jogo(i,j,'quartas') for i,j in zip(aprovados[::2],aprovados[1::2],strict=True)]
    s=[vencedor(j) for j in q]
    semis=[]
    for a,b in zip(s[::2],s[1::2],strict=True):
        ida,volta=sorted((j for j in c['semis'] if {a,b}==set(j[1:3])),key=lambda j:j[0])
        semis.append((ida,volta))
    return o,q,semis,c['final']


def campos():
    grupos=EDICAO['grupos']
    blocos=[]
    for letras in ('ABCDE','FGHIJ'):
        ids=[IDS[r[0]] for g in letras for r in grupos[g]['tabela']]
        check(len(set(ids))==17,'Corte de inscritos inválido')
        blocos.append(ids)
    return blocos


def cabecalho():
    o,q,s,_=fases()
    canon=lambda n:ID_RANK.index(IDS[n])
    numeros=lambda a:'{'+','.join(map(str,a))+'}'
    g=EDICAO['grupos']
    linhas=['static const uint32_t caliente_ids[34]='+numeros(ID_RANK)+';',
            'static const uint8_t caliente_tamanhos[10]='+numeros(len(g[l]['tabela']) for l in g)+';',
            'static const uint8_t caliente_grupos[10][4]={']
    for l in g:
        linhas.append('  '+numeros(sorted(canon(r[0]) for r in g[l]['tabela']))+',')
    linhas.extend(('};','static const uint8_t caliente_grade[2][21][3]={'))
    for letras in ('ABCDE','FGHIJ'):
        grades=[numeros((r,canon(a),canon(b))) for l in letras for r,_,a,b,*_ in g[l]['jogos']]
        check(len(grades)==21,'Grade de grupo truncada')
        linhas.append('  {'+','.join(grades)+'},')
    linhas.append('};')
    for k,j in (('oitavas',[(dia(x[0]),0) for x in o]),('quartas',[(dia(x[0]),0) for x in q]),
                ('semis',[tuple(dia(x[0]) for x in par) for par in s])):
        linhas.append(f'static const uint16_t caliente_datas_{k}[][2]={{'+','.join(numeros(d) for d in j)+'};')
    return '\n'.join((*linhas,''))


def compor(anterior,fonte):
    shutil.copytree(anterior,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'caliente_runtime.h',fonte/'caliente_runtime.h')
    (fonte/'caliente_2026.h').write_text(cabecalho(),'utf8')
    mudancas={
        'brasil_grid.h': [('|| value==1252 || value==2276','|| value==1252 || value==2276 || value==1567 || value==2591')],
        'copa_venezuela.h': [('turno ? 91u : n==8 ? 24u', 'turno ? 91u : n==17 ? 21u : n==8 ? 24u')],
        'brasil_regional.h': [
            ('#include "apf_primera_c.h"','#include "apf_primera_c.h"\n#include "caliente_runtime.h"'),
            ('  ofib_tick(year,day);','  ofib_tick(year,day);\n  caliente_tick(year,day);'),
        ],
        'fl26swiss.c': [
            ('static int apf_copa_banco_ativo(void);','static int apf_copa_banco_ativo(void);\n'
             'static int caliente_ativo(void);\nstatic uint32_t caliente_campeao(int ano);'),
            ('  if (reg==541 && apf_copa_banco_ativo()) return apf_copa_vencedor(orc_cal_year());',
             '  if (reg==541 && apf_copa_banco_ativo()) return apf_copa_vencedor(orc_cal_year());\n'
             '  if (reg==543 && caliente_ativo()) return caliente_campeao(orc_cal_year());'),
            ('  if (reg==541 && apf_copa_banco_ativo()) return winner_now(reg);',
             '  if ((reg==541 && apf_copa_banco_ativo()) || (reg==543 && caliente_ativo())) return winner_now(reg);'),
            ('  if (ofib_proprio((uint16_t)reg) && reg!=ofib_registrando) return 0;',
             '  if (ofib_proprio((uint16_t)reg) && reg!=ofib_registrando) return 0;\n'
             '  if (caliente_proprio((uint16_t)reg) && reg!=caliente_registrando) return 0;'),
        ],
    }
    for nome,trocas in mudancas.items():
        p=fonte/nome
        s=p.read_text('utf8')
        for a,b in trocas:
            check(s.count(a)==1,'Ponto de composição divergente em '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('anterior','fonte'):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    compor(a.anterior.resolve(strict=True),a.fonte.resolve())
