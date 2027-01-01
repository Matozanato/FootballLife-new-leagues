"""Substitui a Superliga BetPlay genérica pela série dos campeões da elite."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir
from caliente_integrar import DIR, ZIG
from caliente_publicar import conferir, gravar


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'superliga_colombia_runtime.h',saida/'superliga_colombia_runtime.h')
    for nome,a,b in (
        ('brasil_regional.h','#include "colombia_ascenso_runtime.h"','#include "colombia_ascenso_runtime.h"\n#include "superliga_colombia_runtime.h"'),
        ('brasil_regional.h','  cotorneo_tick(year,day);','  cotorneo_tick(year,day);\n  col_super_tick(year,day);'),
        ('brasil_engine.h','{3412,3412,3412,3412}}','{3412,3412,3412,3412},{131}}'),
        ('brasil_engine.h','{50,51,52,54}}','{50,51,52,54},{54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+7 && cotorneo_ativo()) return COTORNEO_KO;',
         '  if (cp==BR_LOCAL_CP+7 && cotorneo_ativo()) return COTORNEO_KO;\n'
         '  if (cp==BR_LOCAL_CP+8 && col_super_ativa()) return COL_SUPER;'),
        ('brasil_engine.h','  if (reg==COTORNEO_KO && cotorneo_ativo()) return BR_LOCAL_CP+7;',
         '  if (reg==COTORNEO_KO && cotorneo_ativo()) return BR_LOCAL_CP+7;\n'
         '  if (reg==COL_SUPER && col_super_ativa()) return BR_LOCAL_CP+8;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+7)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+8)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4};','paginas[]={6,2,2,1,5,5,7,4,1};'),
        ('fl26swiss.c','static int betcup_ativa(void);',
         'static int col_super_ativa(void);\nstatic uint32_t col_super_campeao(int ano);\nstatic int betcup_ativa(void);'),
        ('fl26swiss.c','  if (reg==126 && betcup_ativa()) return betcup_campeao(orc_cal_year());',
         '  if (reg==126 && betcup_ativa()) return betcup_campeao(orc_cal_year());\n'
         '  if (reg==131 && col_super_ativa()) return col_super_campeao(orc_cal_year());'),
        ('fl26swiss.c','(reg==126 && betcup_ativa())) return winner_now(reg);',
         '(reg==126 && betcup_ativa()) ||\n      (reg==131 && col_super_ativa())) return winner_now(reg);'),
        ('fl26swiss.c','  if (cotorneo_proprio((uint16_t)reg) && reg!=cotorneo_registrando) return 0;',
         '  if (cotorneo_proprio((uint16_t)reg) && reg!=cotorneo_registrando) return 0;\n'
         '  if (reg==COL_SUPER && col_super_ativa()) return 0;'),
    ):
        p=saida/nome;s=p.read_text('utf8');check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def publicar(candidata,fontes,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    sider=candidata/'SiderAddons';mundo=sider/'livecpk/_FL26Brasil'
    db=table_dir(mundo)
    r=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    e=index(db/'CompetitionEntry.bin','CompetitionEntry')
    times={int.from_bytes(row[:4],'little') for row in e.values() if cid(row,8,11)==124}
    check(cid(r[131],8,2320)==124 and r[131][11]&63==2 and times=={2657,2285},'Abertura da Superliga divergente')
    receitas=(sider/'modules/fl26world.txt',mundo/'fl26world.txt')
    orig=receitas[0].read_bytes()
    check(orig==receitas[1].read_bytes() and b'lphase 131 131 2' not in orig,'Receita divergente')
    sep=b'\r\n' if b'\r\n' in orig else b'\n'
    rec=orig+sep.join((b'lphase 131 131 2',b'lpname 131 Final',''.encode()))
    nome='fl26brasil.dll'
    dll=(sider/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
    check(all(p.read_bytes()==(anterior/nome).read_bytes() for p in dll),'Composição anterior divergente')
    rel={'cid':124,'rid':131,'jogos_2026':[['2026-01-14',2285,2657,1,1],['2026-01-21',2657,2285,3,0]],
         'fontes':['https://dimayor.com.co/wp-content/uploads/2026/01/REGLAMENTO-SUPERLIGA-2026-V4-1-1.pdf',
                   'https://www.dimayor.com.co/2026/01/21/independiente-santa-fe-campeon-de-la-superliga-betplay-dimayor-2026/',
                   'https://dimayor.com.co/wp-content/uploads/2026/01/REGLAMENTO-LIGA-2026-V12.pdf'],
         'validacao':conferir(fontes/nome,rec),
         'limites':['Para 2027, a janela de 14 e 21 de janeiro é provisória até a programação oficial.',
                    'A inscrição usa os campeões da Liga e a ordem de 420 partidas na acumulada da carreira.',
                    'Na igualdade integral para mando ou vaga, a projeção utiliza sorteio determinístico.',
                    'A atuação do histórico no carregamento em jogo aguarda autorização.']}
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_superliga_colombia.py',fontes],
                         text=True,capture_output=True,encoding='utf8',check=True)
    rel['replay']=teste.stdout.splitlines()
    dados=dict.fromkeys(receitas,rec)
    dados.update(dict.fromkeys(dll,(fontes/nome).read_bytes()))
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    p=candidata/'Conferencia/ordem2/superliga-colombia.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path)
    a=p.parse_args()
    compor(a.anterior.resolve(strict=True),a.saida.resolve())
