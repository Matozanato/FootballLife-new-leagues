"""Compõe a Nacional B da UFI e a série de acesso dos anos ímpares."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from apf_nacional_b_clubes import DIR, EDICAO, IDS
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar
from pacena import empacotar
from test_campos_seriados import testar as ler_blocos

CID=841
RIDS=(62995,62996,62997,62998,62999,64019,64020)
FASES=(*EDICAO['grupos'],EDICAO['octogonal'])
CORTES=tuple((CID,2026,r,p,n,14) for r,p,n in zip(RIDS[:4],(1,5,9,12),(4,4,3,3),strict=True))


def edicao():
    saida=[]
    for r,f in zip(RIDS[:5],FASES,strict=True):
        campo=f['campo'];jogos=f['jogos']
        dias=[min(dia(d) for i,_,_,d,*_ in jogos if i==k) for k in range(1,max(j[0] for j in jogos)+1)]
        check(dias==sorted(set(dias)),'Datas nominais da UFI coincidentes')
        grade=[(i,campo.index(a),campo.index(b)) for i,a,b,*_ in jogos]
        ajustes=[(r,IDS[a],IDS[b],dias[i-1],dia(d)) for i,a,b,d,*_ in jogos if dias[i-1]!=dia(d)]
        saida.append((grade,dias,ajustes))
    return saida


def cabecalho():
    def v(xs):return '{'+','.join(map(str,xs))+'}'
    campos=[g['campo'] for g in FASES];q=[t for g in campos[:4] for t in g[:2]]
    e=edicao();d=[dia(g[2]) for g in EDICAO['semis']];f=[dia(g[2]) for g in EDICAO['final']]
    itens=[('uint32_t','apf_nb_inscritos[4][4]',v(v(IDS[t] for t in g) for g in campos[:4])),
           ('uint8_t','apf_nb_larguras[5]',v(map(len,campos))),
           ('uint8_t','apf_nb_sementes[8]',v(q.index(i) for i in campos[4])),
           ('uint16_t','apf_nb_primeiro[5]',v(dias[0] for _,dias,_ in e)),
           ('uint8_t','apf_nb_grades[5][56][3]',v(v(v(x) for x in g) for g,_,_ in e)),
           ('uint16_t','apf_nb_semis_datas[2][2]',v(v(x) for x in zip(d[:2],d[2:],strict=True))),
           ('uint16_t','apf_nb_final_datas[1][2]',v([v(f)])),
           ('uint16_t','apf_nb_promocao_datas[1][2]',v([v((330,338))]))]
    return ''.join(f'static const {tipo} {nome}={valores};\n' for tipo,nome,valores in itens)


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    j,=[j for j,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days ')]
    for r,(_,dias,ajustes) in zip(RIDS[:5],edicao(),strict=True):
        ls[i]+=' '+' '.join(map(str,(r,len(dias),*dias)))
        if ajustes:ls[j]+=' '+' '.join(str(v) for a in ajustes for v in a)
    ls.append(f'league {RIDS[0]} cid={CID} region=95 country=150 conf=4 slot=205 tier=3 above=342 '
              f'promote=0 demote=0 clubs=4 legs=2 cal=1 kickoff={edicao()[0][1][0]} name=Campeonato Nacional B')
    ls.extend('fieldblock '+' '.join(map(str,b)) for b in CORTES)
    for rid,t in zip(RIDS,('Grupo A','Grupo B','Grupo C','Grupo D','Octogonal','Fase final','Promoción'),strict=True):
        ls.extend((f'lphase {RIDS[0]} {rid} {2 if rid>=64019 else 5}',f'lpname {rid} {t}'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    tabs={n:index(db/(n+'.bin'),n) for n in ('Competition','CompetitionRegulation','CompetitionEntry')}
    co,r,e=tabs.values();campo=[IDS[t] for g in FASES[:4] for t in g['campo']]
    check(CID not in co and not set(RIDS)&r.keys() and len(set(campo))==14 and set(campo)<=index(db/'Team.bin','Team').keys(),
          'CID ou campo da UFI divergente')
    row=bytearray(co[231]);row[5],row[7]=CID&255,CID>>8
    row[8:]=b'PY_NACIONAL_B_UFI'.ljust(len(row)-8,b'\0');co[CID]=bytes(row)
    for rid,n,t in zip(RIDS,(4,4,3,3,8,4,2),('Grupo A','Grupo B','Grupo C','Grupo D','Octogonal','Campeonato Nacional B','Promoción Nacional B'),strict=True):
        row=bytearray(r[541 if rid>=64019 else 343]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|n
        row[20:135]=t.encode().ljust(115,b'\0');r[rid]=bytes(row)
    maior=max(e);ref=next(v for v in e.values() if cid(v,8,11)==231)
    for i,t in enumerate(campo,1):
        row=bytearray(ref);struct.pack_into('<II',row,0,t,maior+i)
        row[8],row[11],row[9]=CID&255,CID>>8,i;e[maior+i]=bytes(row)
    for p in db.glob('*.bin'):
        if p.stem in tabs:(dest/p.name).write_bytes(empacotar(p,[tabs[p.stem][i] for i in sorted(tabs[p.stem])]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for n in ('apf_nacional_b_runtime.h','apf_nacional_b_menu.h'):shutil.copy2(DIR/n,saida)
    (saida/'apf_nacional_b_dados.h').write_text(cabecalho(),'utf8')
    for n,a,b in (
        ('brasil_regional.h','#include "ascenso_ec_runtime.h"','#include "ascenso_ec_runtime.h"\n#include "apf_nacional_b_runtime.h"'),
        ('brasil_regional.h','  apf_super_tick(year,day);','  apf_super_tick(year,day);\n  apf_nb_tick(year,day);'),
        ('fl26swiss.c','  if (asc_ec_proprio((uint16_t)reg)',
         '  if (apf_nb_propria((uint16_t)reg) && reg!=apf_nb_registrando) return 0;\n  if (asc_ec_proprio((uint16_t)reg)'),
        ('fl26swiss.c','      if (asc_ec_proprio(rid))',
         '      if (apf_nb_propria(rid) && rid<=APF_NB_OITO) width=apf_nb_larguras[rid-APF_NB_BASE];\n      if (asc_ec_proprio(rid))'),
        ('fl26swiss.c','static int apf_honor_ativa(void);','static int apf_nb_ativa(void);\n'
         'static uint32_t apf_nb_vencedor(uint16_t r,int ano);\nstatic int apf_honor_ativa(void);'),
        ('fl26swiss.c','  if (reg==542 && apf_honor_ativa())',
         '  if ((reg==64019 || reg==64020) && apf_nb_ativa()) return apf_nb_vencedor(reg,orc_cal_year());\n'
         '  if (reg==542 && apf_honor_ativa())'),
        ('fl26swiss.c','#include "ascenso_ec_menu.h"','#include "ascenso_ec_menu.h"\n#include "apf_nacional_b_menu.h"'),
        ('fl26swiss.c','  if (comp==ASC_EC_CID',
         '  if (comp==APF_NB_CID && apf_nb_ativa() && br_reg_matches(APF_NB_BASE,orc_cal_year(),NULL)) {\n'
         '    apf_nb_menu.ngroups=br_reg_matches(APF_NB_OITO,orc_cal_year(),NULL)?5:4;\n'
         '    return &apf_nb_menu;\n  }\n  if (comp==ASC_EC_CID'),
        ('fl26swiss.c','  if (cfg==&asc_ec_menu) return asc_ec_paginas(orc_cal_year());',
         '  if (cfg==&apf_nb_menu) return apf_nb_paginas(orc_cal_year());\n  if (cfg==&asc_ec_menu) return asc_ec_paginas(orc_cal_year());'),
        ('fl26swiss.c','    else if (br_group_config==&asc_ec_menu)',
         '    else if (br_group_config==&apf_nb_menu && pg_grp[g]==4) nm="Octogonal";\n    else if (br_group_config==&asc_ec_menu)'),
        ('fl26swiss.c','cfg!=&cperu_menu && cfg!=&asc_ec_menu','cfg!=&cperu_menu && cfg!=&asc_ec_menu && cfg!=&apf_nb_menu'),
        ('brasil_engine.h','{540},{542}};','{540},{542},{64019,64019},{64020}};'),
        ('brasil_engine.h','{50,51,50,50,51,52,53,54},{54},{54}}','{50,51,50,50,51,52,53,54},{54},{54},{53,54},{54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+27','  if (cp==BR_LOCAL_CP+28 && apf_nb_ativa()) return APF_NB_CHAVE;\n'
         '  if (cp==BR_LOCAL_CP+29 && apf_nb_ativa()) return APF_NB_PROMO;\n  if (cp==BR_LOCAL_CP+27'),
        ('brasil_engine.h','  if (reg==APF_SUPER','  if (reg==APF_NB_CHAVE && apf_nb_ativa()) return BR_LOCAL_CP+28;\n'
         '  if (reg==APF_NB_PROMO && apf_nb_ativa()) return BR_LOCAL_CP+29;\n  if (reg==APF_SUPER'),
        ('brasil_engine.h','cp<=BR_LOCAL_CP+27','cp<=BR_LOCAL_CP+29'),
        ('brasil_engine.h','1,3,4,8,1,1};','1,3,4,8,1,1,2,1};'),
    ):
        p=saida/n;s=p.read_text('utf8')
        check(s.count(a)==1,'Composição da Nacional B divergente '+a);p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def publicar(candidata,palco,fonte,anterior,join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    n='fl26brasil.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(cfg[1].read_bytes()==raw and receita(raw)==novo and all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),
          'Composição anterior divergente')
    validate(m,palco)
    v=ler_blocos(join,palco,[list(c) for c in CORTES],s/'modules/brasil_config.lua')
    check([r[6:] for r in v]==[[IDS[t] for t in g['campo']] for g in FASES[:4]],'Leitura dos 14 participantes divergente')
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_apf_nacional_b.py',fonte],text=True,
                         encoding='utf8',capture_output=True,check=True)
    dados=dict.fromkeys(cfg,novo);dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()))
    for n in ('Competition.bin','CompetitionRegulation.bin','CompetitionEntry.bin'):
        dados[table_dir(m)/n]=(table_dir(palco)/n).read_bytes()
    rel={'cid':CID,'rids':RIDS,'fontes':EDICAO['fontes'],'inscritos':list(IDS),'replay':teste.stdout.splitlines(),
         'controles':conferir(fonte/'fl26brasil.dll',novo),'divergencias_octogonal':EDICAO['octogonal']['divergencias'],
         'limites':['As vagas e datas seguintes usam 2026 como referência. Naciones Unidas é reserva projetada para Quinceno quando no nível superior.',
                    'O acesso alterna vaga direta e série com o vice da B metropolitana conforme os precedentes documentados de 2026 e 2025.',
                    'A inscrição física na Intermedia depende da combinação com as vagas e descensos da B metropolitana.'],
         'sha256':{str(p.relative_to(candidata)):sha256(x).hexdigest() for p,x in dados.items()}}
    dados[candidata/'Conferencia/ordem2/nacional-b-paraguai.json']=(json.dumps(rel,ensure_ascii=False,indent=1)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destino',type=Path)
    s=p.add_mutually_exclusive_group(required=True);s.add_argument('--fontes',type=Path);s.add_argument('--banco',type=Path)
    s.add_argument('--publicar',nargs=4,type=Path)
    a=p.parse_args();d=a.destino.resolve()
    if a.fontes:compor(a.fontes.resolve(strict=True),d)
    elif a.banco:montar(a.banco.resolve(strict=True)/'SiderAddons/livecpk/_FL26Brasil',d)
    else:print(publicar(d,*(v.resolve(strict=True) for v in a.publicar)))
