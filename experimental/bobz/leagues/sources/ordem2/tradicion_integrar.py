"""Compõe a Tradición Copera no banco portátil e no módulo Brasil."""
import argparse
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, cid, index, table_dir, validate
from caliente_integrar import DIR, ZIG
from caliente_publicar import conferir as validar_dll, gravar
from pacena import empacotar
from test_campos_seriados import testar
from tradicion_copera import EDICAO, cabecalho, conferir
from tradicion_copera_clubes import IDS

CID,REG,CHAVE=844,63002,64128
DLL='fl26brasil.dll'


def grupos():
    return [[IDS[t] for t in campo] for campo in EDICAO['grupos'].values()]


def cortes():
    pos=1
    saida=[]
    for i,g in enumerate(grupos()):
        saida.append([CID,2026,REG+i,pos,len(g),23])
        pos+=len(g)
    return saida


def receita(raw):
    l=raw.decode('utf8').splitlines()
    i,=[i for i,x in enumerate(l) if x.startswith('xline fl26_swiss_br_dates ')]
    j,=[j for j,x in enumerate(l) if x.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    datas=defaultdict(list)
    for r,g,d,a,b,*_ in EDICAO['jogos']:
        dt=date.fromisoformat(d)
        dias=(dt-date(dt.year,1,1)).days
        datas[REG+g-1+(4 if dt.year==2027 else 0)].append((r,dias,IDS[a],IDS[b]))
    for rid,jogos in datas.items():
        rodadas=sorted({r for r,*_ in jogos})
        dias=[min(d for rr,d,*_ in jogos if rr==r) for r in rodadas]
        l[i]+=' '+' '.join(map(str,(rid,len(rodadas),*dias)))
        for r,d,a,b in jogos:
            nominal=dias[rodadas.index(r)]
            if d!=nominal: l[j]+=' '+' '.join(map(str,(rid,a,b,nominal,d)))
    l.append(f'league {REG} cid={CID} region=96 country=151 conf=4 slot=206 tier=4 '
             f'promote=0 demote=0 clubs=6 legs=2 cal=1 kickoff=303 name=Tradición Copera')
    l.extend('fieldblock '+' '.join(map(str,g)) for g in cortes())
    for rid in range(REG,REG+8):
        letra='ABCD'[(rid-REG)%4]
        parte=' · Enero' if rid>=REG+4 else ''
        l.extend((f'lphase {REG} {rid} 5',f'lpname {rid} Grupo {letra}{parte}'))
    l.extend((f'lphase {REG} {CHAVE} 2',f'lpname {CHAVE} Tradición Copera · Eliminatorias'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(l)+nl).encode()


def montar(mundo, palco, cadastros):
    d=table_dir(mundo);a=table_dir(palco);a.mkdir(parents=True)
    nomes=('Competition','CompetitionRegulation','CompetitionEntry')
    co,r,e=(index(d/(n+'.bin'),n) for n in nomes)
    rids=tuple(range(REG,REG+8))+(CHAVE,)
    campo=[t for c in grupos() for t in c]
    check(CID not in co and not set(rids)&r.keys() and len(set(campo))==23 and
          set(campo)<=index(table_dir(cadastros)/'Team.bin','Team').keys(),'Campo ou reserva da Tradición divergente')
    row=bytearray(co[441]);row[5],row[7]=CID&255,CID>>8
    row[8:]=b'PERU_TRADICION_COPERA'.ljust(len(row)-8,b'\0');co[CID]=bytes(row)
    for rid,n in zip(rids,(6,5,6,6,6,4,6,6,8),strict=True):
        row=bytearray(r[543 if rid==CHAVE else 344])
        row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|n
        row[20:135]='Tradición Copera'.encode().ljust(115,b'\0')
        r[rid]=bytes(row)
    maior=max(e);ref=next(v for v in e.values() if cid(v,8,11)==441)
    for pos,t in enumerate(campo,1):
        row=bytearray(ref);struct.pack_into('<II',row,0,t,maior+pos)
        row[8],row[9],row[11]=CID&255,pos,CID>>8
        e[maior+pos]=bytes(row)
    for n,t in zip(nomes,(co,r,e),strict=True):
        p=d/(n+'.bin');(a/p.name).write_bytes(empacotar(p,[t[k] for k in sorted(t)]))
    for p in d.glob('*.bin'):
        if p.stem not in nomes:
            b=table_dir(cadastros)/p.name
            shutil.copy2(b if b.is_file() else p,a/p.name)
    nova=receita((cadastros/'fl26world.txt').read_bytes())
    (palco/'fl26world.txt').write_bytes(nova)
    validate(mundo,palco)
    return nova


def compor(origem,destino):
    shutil.copytree(origem,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for n in ('tradicion_runtime.h','tradicion_estado.h','tradicion_menu.h'):
        shutil.copy2(DIR/n,destino/n)
    (destino/'tradicion_dados.h').write_text(cabecalho(IDS),'utf8')
    for n,a,b in (
        ('brasil_regional.h','#include "ofi_virada.h"','#include "ofi_virada.h"\n#include "tradicion_runtime.h"'),
        ('brasil_regional.h','  cperu_tick(year,day);','  cperu_tick(year,day);\n  tc_tick(year,day);'),
        ('brasil_engine.h','{64127}};','{64127},{64128,64128,64128}};'),
        ('brasil_engine.h','{50,51,52,53,55,54},{54}}','{50,51,52,53,55,54},{54},{51,52,53}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+31','  if (cp==BR_LOCAL_CP+32 && tc_ativa()) return TC_CHAVE;\n  if (cp==BR_LOCAL_CP+31'),
        ('brasil_engine.h','  if (reg==OFI_SUPER','  if (reg==TC_CHAVE && tc_ativa()) return BR_LOCAL_CP+32;\n  if (reg==OFI_SUPER'),
        ('brasil_engine.h','cp<=BR_LOCAL_CP+31','cp<=BR_LOCAL_CP+32'),
        ('brasil_engine.h','1,3,4,8,1,1,2,1,6,1};','1,3,4,8,1,1,2,1,6,1,3};'),
        ('fl26swiss.c','#include "copa_peru_menu.h"','#include "copa_peru_menu.h"\n#include "tradicion_menu.h"'),
        ('fl26swiss.c','  if (cfg==&cperu_menu) return cperu_classificacao();',
         '  if (cfg==&cperu_menu) return cperu_classificacao();\n  if (cfg==&tc_menu) return tc_tabelas();'),
        ('fl26swiss.c','  if (trfa_field(comp)) return &trfa_menu;',
         '  if (trfa_field(comp)) return &trfa_menu;\n  if (comp==TC_CID && tc_ativa()) return &tc_menu;'),
        ('fl26swiss.c','  if (cperu_proprio((uint16_t)reg)',
         '  if ((reg==TC_CHAVE || (reg>=TC_REG && reg<TC_REG+8 && reg!=tc_registrando)) && tc_ativa()) return 0;\n'
         '  if (cperu_proprio((uint16_t)reg)'),
        ('fl26swiss.c','static int ofi_super_ativa(void);','static int tc_ativa(void);\n'
         'static int tc_resultados(int ano,unsigned fase,uint32_t* w,uint32_t* l);\nstatic int ofi_super_ativa(void);'),
        ('fl26swiss.c','  if (reg==64127 && ofi_super_ativa())',
         '  if (reg==64128 && tc_ativa()) {uint32_t w;return tc_resultados(orc_cal_year()-1,2,&w,NULL)?w:0;}\n'
         '  if (reg==64127 && ofi_super_ativa())'),
    ):
        p=destino/n;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição da Tradición divergente: '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',DLL,
                    'fl26swiss.c','-lkernel32'],cwd=destino,check=True)


def publicar(candidata, origem, fonte, cadastros, join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    sider=candidata/'SiderAddons';m=sider/'livecpk/_FL26Brasil';mods=sider/'modules'
    dlls=(mods/DLL,candidata/'FL26 Mod Studio/pack/modules'/DLL)
    check(all(p.read_bytes()==(origem/DLL).read_bytes() for p in dlls) and
          (mods/'fl26join.dll').read_bytes()==(join/'fl26join.dll').read_bytes(),'Camadas anteriores divergentes')
    check((mods/'fl26world.txt').read_bytes()==(m/'fl26world.txt').read_bytes(),'Receitas divergentes')
    conf=candidata/'Conferencia/ordem2'
    dados=dict.fromkeys(dlls,(fonte/DLL).read_bytes())
    for p in cadastros.rglob('*'):
        if p.is_file():
            rel=p.relative_to(cadastros)
            dados[conf/p.name if rel.parts[0]=='Conferencia' else m/rel]=p.read_bytes()
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        palco=Path(tmp)/'banco'
        nova=montar(m,palco,cadastros)
        campos=testar(join,palco,cortes(),mods/'brasil_config.lua')
        check([x[6:] for x in campos]==grupos(),'O Mod Studio não releu os 23 clubes')
        for n in ('Competition','CompetitionRegulation','CompetitionEntry'):
            p=table_dir(palco)/(n+'.bin')
            dados[table_dir(m)/p.name]=p.read_bytes()
    dados.update(dict.fromkeys((mods/'fl26world.txt',m/'fl26world.txt'),nova))
    replay=subprocess.check_output([sys.executable,'-X','utf8','-B',DIR/'test_tradicion_estado.py',fonte],
                                   text=True,encoding='utf8')
    rel={'cid':CID,'rids':[*range(REG,REG+8),CHAVE],'grupos':grupos(),'fontes':EDICAO['fontes'],
         'abrangencia':conferir(),'replay':replay.splitlines(),'controles':validar_dll(fonte/DLL,nova),
         'sha256_receita':sha256(nova).hexdigest(),
         'limites':['O jogo adiado da terceira rodada conserva a data original enquanto falta a remarcação.',
                    'O cruzamento de quartas e os critérios finais de ponderação são projeções.',
                    'A virada retém os quatro direitos. A inscrição na Liga3 e na Copa Perú depende da integração das divisões de destino.',
                    'Uma carreira iniciada depois da virada aguarda os resultados da sua própria edição.']}
    dados[conf/'tradicion-copera.json']=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destino',type=Path)
    p.add_argument('origem',type=Path)
    p.add_argument('--publicar',nargs=3,type=Path,metavar=('FONTE','CADASTROS','JOIN'))
    a=p.parse_args()
    origem=a.origem.resolve(strict=True)
    if a.publicar:
        print(publicar(a.destino.resolve(strict=True),origem,*(v.resolve(strict=True) for v in a.publicar)))
    else:
        compor(origem,a.destino.resolve())
