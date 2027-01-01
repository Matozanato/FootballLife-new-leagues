"""Instala três fases e quatro regulamentos sob o CID do Ascenso Nacional."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from ascenso_ec_clubes import DIR, EDICAO, IDS
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar
from pacena import empacotar
from test_campos_seriados import testar as ler_blocos

CID=840
RIDS=(62991,62992,62993,62994)
FASES=(EDICAO['grupos'][:4],EDICAO['grupos'][4:],EDICAO['quadrangulares'],[EDICAO['final']])
CHAVES=(0,3,8,11,2,1,10,9,4,7,12,15,6,5,14,13)
CORTES=((CID,2026,RIDS[0],1,24,48),(CID,2026,RIDS[1],25,24,48))
TITULOS=('Fase de Grupos · A a D','Fase de Grupos · E a H','Fase de Clasificación','Cuadrangular Final')


def campos():
    a,b=([t for g in f for t in g['campo']] for f in FASES[:2])
    vagas=[t for g in EDICAO['grupos'] for t in g['campo'][:2]]
    c=[vagas[i] for i in CHAVES];d=[g['campo'][0] for g in EDICAO['quadrangulares']]
    check(all(set(c[4*i:4*i+4])==set(g['campo']) for i,g in enumerate(FASES[2])), 'Classificados da FEF divergentes')
    check(set(d)==set(EDICAO['final']['campo']),'Finalistas divergentes')
    return a,b,c,d


def edicao():
    saida=[]
    for rid,grupos,cl in zip(RIDS,FASES,campos(),strict=True):
        jogos=sorted([p for g in grupos for p in g['jogos']],key=lambda p:p[0])
        dias=[min(dia(d) for k,_,_,d,*_ in jogos if k==r) for r in range(1,max(p[0] for p in jogos)+1)]
        check(dias==sorted(set(dias)),'Datas nominais coincidentes')
        grade=[(r,cl.index(a),cl.index(b)) for r,a,b,*_ in jogos]
        ajustes=[(rid,IDS[a],IDS[b],dias[r-1],dia(d)) for r,a,b,d,*_ in jogos if dias[r-1]!=dia(d)]
        saida.append((grade,dias,ajustes))
    return saida


def cabecalho():
    e=edicao();c=campos()
    def v(xs):return '{'+','.join(map(str,xs))+'}'
    valores=[('uint32_t','asc_ec_inscritos[2][24]',v(v(IDS[t] for t in g) for g in c[:2])),
             ('uint8_t','asc_ec_larguras[4]',v(map(len,c))),('uint8_t','asc_ec_chaves[16]',v(CHAVES)),
             ('uint8_t','asc_ec_jogos[4]',v(len(g) for g,_,_ in e)),
             ('uint16_t','asc_ec_primeiras[4]',v(d[0] for _,d,_ in e)),
             ('uint8_t','asc_ec_grades[4][120][3]',v(v(v(x) for x in g) for g,_,_ in e))]
    return ''.join(f'static const {tipo} {nome}={conteudo};\n' for tipo,nome,conteudo in valores)


def receita(raw):
    ls=raw.decode().splitlines();i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    j,=[j for j,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days ')]
    for r,(_,dias,ajustes) in zip(RIDS,edicao(),strict=True):
        ls[i]+=' '+' '.join(map(str,(r,len(dias),*dias)))
        if ajustes:ls[j]+=' '+' '.join(str(v) for a in ajustes for v in a)
    ls.append(f'league {RIDS[0]} cid={CID} region=94 country=149 conf=4 slot=203 tier=3 above=341 '
              f'promote=0 demote=0 clubs=24 legs=2 cal=1 kickoff={edicao()[0][1][0]} name=Ascenso Nacional Ecuador')
    ls.extend('fieldblock '+' '.join(map(str,b)) for b in CORTES)
    for rid,titulo in zip(RIDS,TITULOS,strict=True):
        ls.extend((f'lphase {RIDS[0]} {rid} 5',f'lpname {rid} {titulo}'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    tabs={n:index(db/(n+'.bin'),n) for n in ('Competition','CompetitionRegulation','CompetitionEntry')}
    co,r,e=tabs.values();campo=[IDS[t] for g in campos()[:2] for t in g]
    check(CID not in co and not set(RIDS)&r.keys() and len(set(campo))==48 and set(campo)<=index(db/'Team.bin','Team').keys(),
          'Cadastro ou reserva do Ascenso divergente')
    row=bytearray(co[228]);row[5],row[7]=CID&255,CID>>8
    row[8:]=b'ECU_ASCENSO_NACIONAL'.ljust(len(row)-8,b'\0');co[CID]=bytes(row)
    for rid,n,rotulo in zip(RIDS,(24,24,16,4),TITULOS,strict=True):
        row=bytearray(r[341]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|n
        row[20:135]=rotulo.encode().ljust(115,b'\0');r[rid]=bytes(row)
    maior=max(e);ref=next(v for v in e.values() if cid(v,8,11)==228)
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
    for n in ('ascenso_ec_runtime.h','ascenso_ec_menu.h'):shutil.copy2(DIR/n,saida)
    (saida/'ascenso_ec_dados.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "apf_honor_runtime.h"','#include "apf_honor_runtime.h"\n#include "ascenso_ec_runtime.h"'),
        ('brasil_regional.h','  ce_tick(year,day);','  ce_tick(year,day);\n  asc_ec_tick(year,day);'),
        ('fl26swiss.c','  if (liga3_proprio((uint16_t)reg) && reg!=liga3_registrando) return 0;',
         '  if (asc_ec_proprio((uint16_t)reg) && reg!=asc_ec_registrando) return 0;\n'
         '  if (liga3_proprio((uint16_t)reg) && reg!=liga3_registrando) return 0;'),
        ('fl26swiss.c','      if (liga3_proprio(rid) && rid>=62976',
         '      if (asc_ec_proprio(rid)) width=asc_ec_larguras[rid-ASC_EC_A];\n      if (liga3_proprio(rid) && rid>=62976'),
        ('fl26swiss.c','BR_FIXTURE_MAX = 5120','BR_FIXTURE_MAX = 5504'),
        ('fl26swiss.c','#include "copa_peru_menu.h"','#include "copa_peru_menu.h"\n#include "ascenso_ec_menu.h"'),
        ('fl26swiss.c','  if (comp==CPERU_CID',
         '  if (comp==ASC_EC_CID && asc_ec_ativo() && br_reg_matches(ASC_EC_A,orc_cal_year(),NULL)) {\n'
         '    int ano=orc_cal_year();\n'
         '    asc_ec_menu.ngroups=br_reg_matches(ASC_EC_FINAL,ano,NULL)?13:br_reg_matches(ASC_EC_A+2,ano,NULL)?12:8;\n'
         '    return &asc_ec_menu;\n  }\n  if (comp==CPERU_CID'),
        ('fl26swiss.c','  if (cfg==&cperu_menu) return cperu_classificacao();',
         '  if (cfg==&asc_ec_menu) return asc_ec_paginas(orc_cal_year());\n  if (cfg==&cperu_menu) return cperu_classificacao();'),
        ('fl26swiss.c','    else if (br_group_config==&cperu_menu)',
         '    else if (br_group_config==&asc_ec_menu) {\n'
         '      unsigned p=pg_grp[g];\n'
         '      if (p==12) nm="Cuadrangular Final";\n'
         '      else {snprintf(group_label,sizeof group_label,p<8?"Hexagonal %c":"Clasificación %c",\'A\'+(p<8?p:p-8));nm=group_label;}\n'
         '    } else if (br_group_config==&cperu_menu)'),
        ('fl26swiss.c','cfg!=&ofib_menu && cfg!=&cperu_menu','cfg!=&ofib_menu && cfg!=&cperu_menu && cfg!=&asc_ec_menu'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Composição do Ascenso divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def publicar(candidata,palco,fonte,anterior,join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata portátil de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    n='fl26brasil.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(cfg[1].read_bytes()==raw and receita(raw)==novo and all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),
          'Composição anterior divergente')
    validate(m,palco)
    v=ler_blocos(join,palco,[list(c) for c in CORTES],s/'modules/brasil_config.lua')
    check([r[6:] for r in v]==[[IDS[t] for t in a] for a in campos()[:2]],'Leitura dos 48 participantes divergente')
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_ascenso_ec.py',fonte],text=True,
                         encoding='utf8',capture_output=True,check=True)
    dados=dict.fromkeys(cfg,novo);dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()))
    for n in ('Competition.bin','CompetitionRegulation.bin','CompetitionEntry.bin'):
        dados[table_dir(m)/n]=(table_dir(palco)/n).read_bytes()
    rel={'cid':CID,'rid':RIDS,'fontes':EDICAO['fontes'],'campo_2026':campos()[:2],'replay':teste.stdout.splitlines(),
         'controles':conferir(fonte/'fl26brasil.dll',novo),
         'limites':['Licenças e novas inscrições provinciais ainda exigem dados da FEF. Se a referência entrar na Série B, o Ascenso aguarda sua vaga substituta.',
                    'O jogo interrompido Insutec–Río Aguarico conserva a data nominal até sair a remarcação.',
                    'Os nove jogos em aberto do quadrangular final usam placares de bancada. A troca física com a Série B é uma etapa separada.'],
         'sha256':{str(p.relative_to(candidata)):sha256(x).hexdigest() for p,x in dados.items()}}
    dados[candidata/'Conferencia/ordem2/ascenso-equador.json']=(json.dumps(rel,ensure_ascii=False,indent=1)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destino',type=Path)
    sel=p.add_mutually_exclusive_group(required=True)
    sel.add_argument('--fontes',type=Path);sel.add_argument('--banco',type=Path);sel.add_argument('--publicar',nargs=4,type=Path)
    a=p.parse_args();d=a.destino.resolve()
    if a.fontes:compor(a.fontes.resolve(strict=True),d)
    elif a.banco:montar(a.banco.resolve(strict=True)/'SiderAddons/livecpk/_FL26Brasil',d)
    else:print(publicar(d,*(v.resolve(strict=True) for v in a.publicar)))
