"""Integra as zonas e decisões do Promocional Amateur na candidata de desenvolvimento."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, validate
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar
from pacena import empacotar
from promocional_clubes import DIR, EDICAO, IDS
from test_campos_seriados import testar as ler_blocos

CID=842
RIDS=(63000,63001,64024)
CAMPO=[[IDS[t] for t in z['campo'] if t!='Barrancas FC'] for z in EDICAO['zonas']]
BLOCOS=tuple((CID,ano,r,1+8*i,8,16) for ano in (2026,2027) for i,r in enumerate(RIDS[:2]))
FONTES=[
    'https://assets1.afa.com.ar/2026/BOLETINES/Boletin-Especial-6896---Reglamento-del-Torneo-Promocional-Amateur-2026.pdf',
    'https://www.afa.com.ar/es/posts/se-realizo-el-sorteo-del-torneo-promocional-amateur',
    'https://www.afa.com.ar/es/posts/barrancas-fc-ascendio-a-la-primera-c',
    'https://www.afa.com.ar/es/posts/promocional-amateur-sigue-la-accion',
    'https://es.wikipedia.org/wiki/Torneo_Promocional_Amateur_2026',
    'https://www.soloascenso.com.ar/notas/social-atletico-television/defensores-de-glew-goleo-a-metalurgico-y-se-prendio-arriba/231263',
    'https://es.besoccer.com/equipo/partidos/nautico-hacoaj',
    'https://www.soloascenso.com.ar/notas/juventud-unida/muniz-perdio-por-penales-con-argentino-y-quedo-desafiliado/233768',
]


def grades():
    for r,zona in zip(RIDS,EDICAO['zonas']):
        jogos=zona['jogos'];n=len(zona['campo']);j=max(p[0] for p in jogos)
        dias=[min(dia(d) for k,_,_,d,*_ in jogos if k==i) for i in range(1,j+1)]
        check(dias==sorted(set(dias)),'Datas nominais do Promocional divergentes')
        faixa=[(i,IDS[a],IDS[b]) for i,a,b,*_ in jogos]
        ajs=[(r,IDS[a],IDS[b],dias[i-1],dia(d)) for i,a,b,d,*_ in jogos if dias[i-1]!=dia(d)]
        yield r,n,dias,faixa,ajs
    r=RIDS[1];anel=CAMPO[1].copy();ida=[]
    for i in range(1,8):
        for p in range(4):
            a,b=anel[p],anel[7-p]
            ida.append((i,a,b) if (i+p)%2 else (i,b,a))
        anel.insert(1,anel.pop())
    yield r,8,[d for d in range(143,235,7)],ida+[(i+7,b,a) for i,a,b in ida],[]


def cabecalho():
    fases=EDICAO['fases'];datas={}
    for nome,ordem,jogos in zip(('final','primeira','semis','reduzido','promocao'),
                              ((0,), (0,2,1), (0,1), (0,), (0,)),fases,strict=True):
        n=len(ordem)
        datas[nome]=[(dia(jogos[i][2]),dia(next(r[2] for r in jogos[n:] if r[:2]==jogos[i][1::-1]))) for i in ordem]
    datas['permanencia']=[(dia('2026-10-18'),0)]
    return ''.join(f'static const uint16_t pa_datas_{k}[{len(v)}][2]={{'+','.join(f'{{{a},{b}}}' for a,b in v)+'};\n'
                   for k,v in datas.items())


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    j,=[j for j,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days ')]
    for r,n,dias,faixa,ajustes in grades():
        ls[i]+=' '+' '.join(map(str,(r,len(dias),*dias)))
        if ajustes: ls[j]+=' '+' '.join(str(v) for p in ajustes for v in p)
        flags=n|0x100|0x200|((n&1)*0x400)
        ls.append('xline fl26_swiss_brgrid '+' '.join(map(str,(r,flags,len(dias),len(faixa),*(x for p in faixa for x in p)))))
    for r in RIDS[:2]:
        ls.append(f'league {r} cid={CID} region=17 country=144 conf=4 slot=197 tier=5 '
                  'promote=0 demote=0 clubs=8 legs=2 cal=1 kickoff=143 name=Torneo Promocional Amateur')
    ls.extend('fieldblock '+' '.join(map(str,b)) for b in BLOCOS)
    for r,t,k in zip(RIDS,('Zona A','Zona B','Final, Reducido y Promoción'),(5,5,2),strict=True):
        ls.extend((f'lphase {RIDS[0]} {r} {k}',f'lpname {r} {t}'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    tabs={n:index(db/(n+'.bin'),n) for n in ('Competition','CompetitionRegulation','CompetitionEntry')}
    co, r, e=tabs.values()
    check(CID not in co and not set(RIDS)&r.keys() and set(IDS.values())<=index(db/'Team.bin','Team').keys(),'CID, RIDs ou clubes inválidos')
    row=bytearray(co[830]);row[5],row[7]=CID&255,CID>>8
    row[8:]=b'AR_PROMOCIONAL_AMATEUR'.ljust(len(row)-8,b'\0');co[CID]=bytes(row)
    for rid,ref,n,t in zip(RIDS,(56320,56320,57344),(8,8,6),('Zona A','Zona B','Promocional - fases finales'),strict=True):
        row=bytearray(r[ref]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|n
        row[20:135]=t.encode().ljust(115,b'\0');r[rid]=bytes(row)
    maior=max(e);ref=next(v for v in e.values() if cid(v,8,11)==830)
    for i,t in enumerate(CAMPO[0]+CAMPO[1],1):
        row=bytearray(ref);struct.pack_into('<II',row,0,t,maior+i)
        row[8],row[11],row[9]=CID&255,CID>>8,i;e[maior+i]=bytes(row)
    for p in db.glob('*.bin'):
        if p.stem in tabs: (dest/p.name).write_bytes(empacotar(p,[tabs[p.stem][i] for i in sorted(tabs[p.stem])]))
        else: shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for n in ('promocional_runtime.h','promocional_menu.h'):
        shutil.copy2(DIR/n,saida)
    (saida/'promocional_dados.h').write_text(cabecalho(),'utf8')
    for n,a,b in (
        ('brasil_regional.h','#include "apf_profissionais_runtime.h"','#include "apf_profissionais_runtime.h"\n#include "promocional_runtime.h"'),
        ('brasil_regional.h','  apf_prof_tick(year,day);','  apf_prof_tick(year,day);\n  pa_tick(year,day);'),
        ('fl26swiss.c','#include "apf_nacional_b_menu.h"','#include "apf_nacional_b_menu.h"\n#include "promocional_menu.h"'),
        ('fl26swiss.c','  if (comp==APF_NB_CID','  if (comp==PA_CID && pa_ativa()) return &pa_menu;\n  if (comp==APF_NB_CID'),
        ('fl26swiss.c','  if (cfg==&apf_nb_menu)','  if (cfg==&pa_menu) return pa_paginas(orc_cal_year());\n  if (cfg==&apf_nb_menu)'),
        ('fl26swiss.c','br_group_config==&ofib_menu?"Serie %c":"Grupo %c"',
         'br_group_config==&ofib_menu?"Serie %c":br_group_config==&pa_menu?"Zona %c":"Grupo %c"'),
        ('fl26swiss.c','cfg!=&asc_ec_menu && cfg!=&apf_nb_menu','cfg!=&asc_ec_menu && cfg!=&apf_nb_menu && cfg!=&pa_menu'),
        ('brasil_engine.h','{64020}};','{64020},{64024,64024,64024,64024,64024,64024}};'),
        ('brasil_engine.h','{53,54},{54}}','{53,54},{54},{50,51,52,53,55,54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+29','  if (cp==BR_LOCAL_CP+30 && pa_ativa()) return PA_KO;\n  if (cp==BR_LOCAL_CP+29'),
        ('brasil_engine.h','  if (reg==APF_NB_PROMO','  if (reg==PA_KO && pa_ativa()) return BR_LOCAL_CP+30;\n  if (reg==APF_NB_PROMO'),
        ('brasil_engine.h','cp<=BR_LOCAL_CP+29','cp<=BR_LOCAL_CP+30'),
        ('brasil_engine.h','1,3,4,8,1,1,2,1};','1,3,4,8,1,1,2,1,6};'),
    ):
        p=saida/n;s=p.read_text('utf8')
        check(s.count(a)==1,'Composição do Promocional divergente '+a);p.write_text(s.replace(a,b),'utf8')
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
    for ano in (2026,2027):
        campos=ler_blocos(join,palco,[list(c) for c in BLOCOS if c[1]==ano],s/'modules/brasil_config.lua')
        check([r[6:] for r in campos]==CAMPO,f'Inscrição do Promocional divergente em {ano}')
    replay=subprocess.check_output([sys.executable,'-X','utf8','-B',DIR/'test_promocional.py',fonte],encoding='utf8')
    dados=dict.fromkeys(cfg,novo);dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()))
    for n in ('Competition.bin','CompetitionRegulation.bin','CompetitionEntry.bin'):
        dados[table_dir(m)/n]=(table_dir(palco)/n).read_bytes()
    rel={'cid':CID,'rids':RIDS,'fontes':FONTES,'edicao_2026':list(IDS),'abertura_2027':CAMPO,'replay':replay.splitlines(),
         'controles':conferir(fonte/'fl26brasil.dll',novo),
         'limites':['Os dois grupos projetados de oito omitem o Barrancas, classificado à C. Convites de 2027 seguem em aberto.',
                    'Os mandos e datas são os de 2026 para campos históricos. A grade de oito da Zona B usa rodízio projetado.',
                    'O leitor preserva os direitos esportivos em janeiro. A inscrição física e a readmissão de desafiliados seguem pendentes.'],
         'sha256':{str(p.relative_to(candidata)):sha256(x).hexdigest() for p,x in dados.items()}}
    dados[candidata/'Conferencia/ordem2/promocional-argentina.json']=(json.dumps(rel,ensure_ascii=False,indent=1)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destino',type=Path)
    s=p.add_mutually_exclusive_group(required=True);s.add_argument('--fontes',type=Path);s.add_argument('--banco',type=Path)
    s.add_argument('--publicar',nargs=4,type=Path)
    a=p.parse_args();d=a.destino.resolve()
    if a.fontes: compor(a.fontes.resolve(strict=True),d)
    elif a.banco: montar(a.banco.resolve(strict=True)/'SiderAddons/livecpk/_FL26Brasil',d)
    else: print(publicar(d,*(v.resolve(strict=True) for v in a.publicar)))
