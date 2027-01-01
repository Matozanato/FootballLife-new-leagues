"""Instala a Copa Ecuador e a Supercopa no banco composto."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar
from copa_equador import DIR, EDICAO, chave
from pacena import empacotar
from test_campos_seriados import testar as ler_blocos

RIDS=(1563,2587,3611)
CORTES=((437,2026,1563,1,4,51),(437,2026,2587,5,31,51),(437,2026,3611,36,16,51))


def cabecalho():
    def v(xs):return '{'+','.join(map(str,xs))+'}'
    pre,resto,elite,slot,mapas=chave()
    previa=resto[:slot]+[0]+resto[slot:]
    b=[t for t in previa if 73490<=t<=73501]
    check(len(b)==12 and len(set(b))==12,'A Série B precisa ter os 12 inscritos')
    linhas=[f'static const uint32_t ce_pre[4]={v(pre)};',f'static const uint32_t ce_previos[32]={v(previa)};',
            f'static const uint32_t ce_b[12]={v(b)};',f'static const uint32_t ce_elite[16]={v(elite)};',
            f'static const unsigned ce_vaga={slot};',
            'static const uint8_t ce_cruzamentos[]='+v(t for r in mapas for t in r)+';']
    for i,partidas in enumerate(EDICAO['fases']):
        ds=[(dia(m[0]),0) for m in partidas] if i!=6 else [
            (dia(a[0]),dia(b[0])) for a,b in zip(partidas[::2],partidas[1::2],strict=True)]
        linhas.append(f'static const uint16_t ce_d{i}[{len(ds)}][2]='+v(v(x) for x in ds)+';')
    return '\n'.join((*linhas,''))


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'copa_equador_runtime.h',saida)
    (saida/'copa_equador_dados.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "equador_2027_runtime.h"','#include "equador_2027_runtime.h"\n#include "copa_equador_runtime.h"'),
        ('brasil_regional.h','  ec27_tick(year,day);','  ec27_tick(year,day);\n  ce_tick(year,day);'),
        ('fl26swiss.c','static int arg_copas_ativas(void);',
         'static int ce_ativa(void);\nstatic uint32_t ce_campeao(uint16_t rid,int ano);\nstatic int arg_copas_ativas(void);'),
        ('fl26swiss.c','  if (reg==59 && ca_ativa()) return ca_campeao(orc_cal_year());',
         '  if (reg==59 && ca_ativa()) return ca_campeao(orc_cal_year());\n'
         '  if ((reg==539 || reg==540) && ce_ativa()) return ce_campeao(reg,orc_cal_year());'),
        ('fl26swiss.c','  if (c->reg==59 && ca_ativa()) return 0;',
         '  if ((c->reg==59 && ca_ativa()) || (c->reg==539 && ce_ativa())) return 0;'),
        ('fl26swiss.c','    if (cs->reg==ARG_SUPER && arg_copas_ativas()) continue;',
         '    if ((cs->reg==ARG_SUPER && arg_copas_ativas()) || (cs->reg==CE_SUPER && ce_ativa())) continue;'),
        ('fl26swiss.c','  if (ca_propria((uint16_t)reg) ||','  if (ca_propria((uint16_t)reg) || ce_propria((uint16_t)reg) ||'),
        ('brasil_engine.h','br_chile_pg[][7]','br_chile_pg[][8]'),
        ('brasil_engine.h','br_chile_kind[][7]','br_chile_kind[][8]'),
        ('brasil_engine.h','{2272,2272,2272,2272}}',
         '{2272,2272,2272,2272},{1563,1563,2587,539,539,539,539,539},{540}}'),
        ('brasil_engine.h','{52,53,54},{51,52,53,54}}',
         '{52,53,54},{51,52,53,54},{50,51,50,50,51,52,53,54},{54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+24',
         '  if (cp==BR_LOCAL_CP+25 && ce_ativa()) return CE_COPA;\n'
         '  if (cp==BR_LOCAL_CP+26 && ce_ativa()) return CE_SUPER;\n  if (cp==BR_LOCAL_CP+24'),
        ('brasil_engine.h','  if (reg==EC27_CHAVE',
         '  if (reg==CE_COPA && ce_ativa()) return BR_LOCAL_CP+25;\n'
         '  if (reg==CE_SUPER && ce_ativa()) return BR_LOCAL_CP+26;\n  if (reg==EC27_CHAVE'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+24)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+26)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5,7,4,4,1,2,1,3,4};',
         'paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5,7,4,4,1,2,1,3,4,8,1};'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('league 224 ')]
    check(' cupall=1 ' in ls[i],'Receita da Copa Ecuador divergente')
    ls[i]=ls[i].replace(' cupall=1 ',' ')
    i,=[i for i,l in enumerate(ls) if l.startswith('jline fl26_join_chain_fields ')]
    l=ls[i].split();l.remove('539');ls[i]=' '.join(l)
    ls.extend('fieldblock '+' '.join(map(str,v)) for v in CORTES)
    ls.extend(('lphase 539 539 2','lpname 539 Copa Ecuador','lphase 540 540 2','lpname 540 Supercopa Ecuador'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    e=index(db/'CompetitionEntry.bin','CompetitionEntry')
    pre,resto,elite,*_=chave();times=pre+resto+elite
    check(set(times)<=index(db/'Team.bin','Team').keys() and not regs.keys()&set(RIDS),'Campo ou RIDs da Copa Ecuador divergentes')
    base=bytearray(regs[539]);base[11]=(base[11]&192)|32;regs[539]=bytes(base)
    for rid,n,nome in zip(RIDS,(4,31,16),('Clasificatoria','Fase previa','Serie A'),strict=True):
        row=bytearray(base);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[11]=(row[11]&192)|n;row[20:135]=nome.encode().ljust(115,b'\0');regs[rid]=bytes(row)
    orig=sorted((r for r in e.values() if cid(r,8,11)==437),key=lambda r:r[9])
    check([p[9] for p in orig]==list(range(1,29)),'Campo original divergente')
    maior=max(e)
    for i,t in enumerate(times,1):
        num=u32(orig[i-1],4) if i<=28 else maior+i-28
        row=bytearray(orig[i-1] if i<=28 else orig[0]);row[9]=i
        struct.pack_into('<II',row,0,t,num);e[num]=bytes(row)
    orig=sorted((r for r in e.values() if cid(r,8,11)==438),key=lambda r:r[9])
    check([p[9] for p in orig]==[1,2],'Campo anterior da Supercopa divergente')
    for r,t in zip(orig,(73479,2659),strict=True):e[u32(r,4)]=struct.pack('<I',t)+r[4:]
    for p in db.glob('*.bin'):
        if p.stem in ('CompetitionRegulation','CompetitionEntry'):
            rows=regs if p.stem=='CompetitionRegulation' else e
            (dest/p.name).write_bytes(empacotar(p,[rows[i] for i in sorted(rows)]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def publicar(candidata,palco,fonte,anterior,join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    check(cfg[1].read_bytes()==raw and receita(raw)==novo,'Receita de publicação divergente')
    validate(m,palco)
    n='fl26brasil.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),'Composição anterior divergente')
    check((s/'modules/fl26join.dll').read_bytes()==(join/'fl26join.dll').read_bytes(),'Join de origem divergente')
    a,b,c,*_=chave();times=a+b+c
    vetores=ler_blocos(join,palco,[list(x) for x in CORTES],s/'modules/brasil_config.lua')
    check([c for v in vetores for c in v[6:]]==times,'Leitura dos 51 inscritos divergente')
    dados=dict.fromkeys(cfg,novo)
    dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()))
    for t in ('CompetitionRegulation.bin','CompetitionEntry.bin'):
        dados[table_dir(m)/t]=(table_dir(palco)/t).read_bytes()
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_copa_equador.py',fonte],
                         text=True,encoding='utf8',capture_output=True,check=True)
    rel={'cid':437,'rids':[*RIDS,539,540],'inscritos_2026':times,'blocos':CORTES,'fontes':EDICAO['fontes'],
         'controles':conferir(fonte/n,novo),'replay':teste.stdout.splitlines(),
         'limites':['Os 28 clubes profissionais seguintes vêm de suas divisões. Os provinciais e amadores ainda conservam referência de 2026.',
                    'As janelas de 2027 e a sede da Supercopa aguardam programação da FEF.',
                    'Se um campeão provincial de referência entrar nas Séries A/B, o campo aguarda a vaga provincial substituta.',
                    'A final de 2026 e os resultados alternativos da bancada são simulados.'],
         'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}}
    p=candidata/'Conferencia/ordem2/copa-equador.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true');p.add_argument('--publicar',nargs=3,type=Path)
    a=p.parse_args()
    if a.publicar:
        print(publicar(a.anterior.resolve(strict=True),a.saida.resolve(strict=True),*a.publicar))
    else:
        montar(a.anterior,a.saida) if a.banco else compor(a.anterior,a.saida)
