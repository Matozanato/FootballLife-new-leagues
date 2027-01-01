"""Compõe o calendário da División de Honor e a Supercopa Paraguay."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, u32
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar
from pacena import empacotar

DIR=Path(__file__).resolve().parent
EDICAO=json.loads((DIR/'apf_honor_2026.json').read_bytes())
FONTES=[*EDICAO['fontes'],
        'https://www.apf.org.py/supercopa-paraguay',
        'https://statics-maker.llt-services.com/apf/documents/2025/07/04/1f666b8e-5a0b-436c-aadc-53faf0f48581-691.pdf',
        'https://www.apf.org.py/noticias/el-estadio-la-huerta-recibira-la-final-2026-de-la-copa-paraguay',
        'https://www.abc.com.py/deportes/futbol/2026/11/10/fecha-definida-para-la-supercopa-paraguay/']


def grade():
    partidas=EDICAO['partidas']
    g=[225,12|0xb00,44,264]
    g.extend(x for r,a,b,*_ in partidas for x in (r,a,b))
    por_rodada=defaultdict(list)
    for r,_,_,data,*_ in partidas:por_rodada[r].append(dia(data))
    check(sorted(por_rodada)==list(range(1,45)) and all(len(v)==6 for v in por_rodada.values()),'Rodada da APF divergente')
    dias=[min(por_rodada[i]) for i in range(1,45)]
    ajustes=[(225,a,b,dias[r-1],dia(data)) for r,a,b,data,*_ in partidas if dia(data)!=dias[r-1]]
    check(dias==sorted(set(dias)) and dias[21]<181<=dias[22],'Calendário da APF divergente')
    return g,dias,ajustes


def receita(raw):
    g,dias,ajustes=grade()
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    ls[i]+=' '+' '.join(map(str,(225,44,*dias)))
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days ')]
    ls[i]+=' '+' '.join(str(x) for a in ajustes for x in a)
    i,=[i for i,l in enumerate(ls) if l.startswith('dates 542 ')]
    del ls[i]
    ls.extend(('xline fl26_swiss_brgrid '+' '.join(map(str,g)),
               'lphase 542 542 2','lpname 542 Supercopa Paraguay'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'apf_honor_runtime.h',saida)
    for nome,a,b in (
        ('brasil_grid.h','if (four && (v[0] != 346',
         'if (four && !(v[0]==225 && v[1]==(12u|BRGRID_REPLACE|BRGRID_RETURN|BRGRID_FOUR) && v[2]==44 && v[3]==264) && (v[0] != 346'),
        ('brasil_grid.h','    unsigned meetings[4]={0};','    unsigned meetings[4]={0};\n    unsigned mandos[2][32][32]={0};'),
        ('brasil_grid.h','    for (unsigned i=0;i<4;i++) if (meetings[i]!=64) return 0;',
         '    for (unsigned i=0;i<4;i++) if (meetings[i]!=(next.reg==225?66:64)) return 0;\n'
         '    if (next.reg==225) for (unsigned i=0;i<next.count;i++) {\n'
         '      brgrid_pair_t* p=next.pairs+i;\n'
         '      if ((p->leg>=2)!=(p->md>=22) || ++mandos[p->md>=22][p->home][p->away]!=1) return 0;\n'
         '    }'),
        ('brasil_grid.h','if ((plan->flags & BRGRID_FOUR) && brgrid_edition == 2026 && pair->leg >= 2 &&',
         'if (reg==346 && (plan->flags & BRGRID_FOUR) && brgrid_edition == 2026 && pair->leg >= 2 &&'),
        ('brasil_regional.h','#include "copa_equador_runtime.h"',
         '#include "copa_equador_runtime.h"\n#include "apf_honor_runtime.h"'),
        ('brasil_regional.h','  apf_copa_tick(year,day);','  apf_copa_tick(year,day);\n  apf_super_tick(year,day);'),
        ('fl26swiss.c','static int ce_ativa(void);',
         'static int apf_honor_ativa(void);\nstatic uint32_t apf_super_campeao(int ano);\nstatic int ce_ativa(void);'),
        ('fl26swiss.c','  if ((reg==539 || reg==540) && ce_ativa())',
         '  if (reg==542 && apf_honor_ativa()) return apf_super_campeao(orc_cal_year());\n  if ((reg==539 || reg==540) && ce_ativa())'),
        ('fl26swiss.c','    if ((cs->reg==ARG_SUPER',
         '    if (cs->reg==APF_SUPER && apf_honor_ativa()) continue;\n    if ((cs->reg==ARG_SUPER'),
        ('fl26swiss.c','  if (ca_propria((uint16_t)reg) ||',
         '  if ((reg==APF_SUPER && apf_honor_ativa()) || ca_propria((uint16_t)reg) ||'),
        ('fl26swiss.c','BR_FIXTURE_MAX = 4608','BR_FIXTURE_MAX = 5120'),
        ('brasil_engine.h','{540}};','{540},{542}};'),
        ('brasil_engine.h','{50,51,50,50,51,52,53,54},{54}}','{50,51,50,50,51,52,53,54},{54},{54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+26','  if (cp==BR_LOCAL_CP+27 && apf_honor_ativa()) return APF_SUPER;\n  if (cp==BR_LOCAL_CP+26'),
        ('brasil_engine.h','  if (reg==CE_SUPER','  if (reg==APF_SUPER && apf_honor_ativa()) return BR_LOCAL_CP+27;\n  if (reg==CE_SUPER'),
        ('brasil_engine.h','cp<=BR_LOCAL_CP+26','cp<=BR_LOCAL_CP+27'),
        ('brasil_engine.h','1,3,4,8,1};','1,3,4,8,1,1};'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Composição da APF divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def publicar(candidata,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil'
    cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    nome='fl26brasil.dll';dll=(s/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
    raw=cfg[0].read_bytes();novo=receita(raw)
    check(cfg[1].read_bytes()==raw and all(p.read_bytes()==(anterior/nome).read_bytes() for p in dll),'Composição anterior divergente')
    db=table_dir(m);p=db/'CompetitionEntry.bin';e=index(p,'CompetitionEntry')
    campo={u32(r,0) for r in e.values() if cid(r,8,11)==229}
    subs={int(a):b for a,b in EDICAO['substituicoes_2027'].items()}
    check(campo=={subs.get(i,i) for i in EDICAO['clubes'].values()},'A abertura da Honor diverge')
    slots=sorted([r for r in e.values() if cid(r,8,11)==440],key=lambda r:r[9])
    check([r[9] for r in slots]==[1,2] and {1261,73502,73519}<=index(db/'Team.bin','Team').keys(),
          'Campo da Supercopa indisponível')
    for row,clube in zip(slots,(73502,1261),strict=True):
        e[u32(row,4)]=struct.pack('<I',clube)+row[4:]
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_apf_honor.py',fonte],text=True,
                         encoding='utf8',capture_output=True,check=True)
    dados=dict.fromkeys(cfg,novo)
    dados.update(dict.fromkeys(dll,(fonte/nome).read_bytes()))
    dados[p]=empacotar(p,[e[i] for i in sorted(e)])
    rel={'fontes':FONTES,'inscritos_2026':EDICAO['clubes'],'abertura_projetada':sorted(campo),
         'campo_inicial_supercopa':[73502,1261],'replay':teste.stdout.splitlines(),
         'controles':conferir(fonte/nome,novo), 'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()},
         'projecoes':['Última rodada do Clausura em 5/12 até a divulgação individual da programação.',
                      'O sorteio futuro reaproveita as vagas e janelas de 2026. A vaga da Copa na Supercopa abre com Recoleta como referência, e a carreira a resolve pelo resultado.',
                      'Empate na primeira posição ou entre os campeões na tabela anual aguarda o critério aplicável. Sede, pênaltis diretos e título automático precisam de conferência em jogo.']}
    dados[candidata/'Conferencia/ordem2/honor-supercopa-paraguai.json']=(json.dumps(rel,ensure_ascii=False,indent=1)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('anterior','fonte'):p.add_argument(nome,type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args();a.anterior=a.anterior.resolve();a.fonte=a.fonte.resolve()
    if a.publicar:print(publicar(a.publicar.resolve(strict=True),a.fonte,a.anterior))
    else:compor(a.anterior,a.fonte)
