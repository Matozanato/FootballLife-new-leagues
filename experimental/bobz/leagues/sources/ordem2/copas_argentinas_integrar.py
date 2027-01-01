"""Compõe Trofeo de Campeones, Supercopas e Recopa de Campeones."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, validate
from caliente_integrar import ZIG
from caliente_publicar import conferir, gravar
from liga_profesional import DIR, EDICAO
from pacena import empacotar

COPAS=(
    (836,64123,'Trofeo de Campeones','ARG_TROFEO_CAMPEONES',(2536,1242)),
    (837,64124,'Supercopa Internacional','ARG_SUPERCOPA_INT',(1238,1242)),
    (838,64125,'Recopa de Campeones','ARG_RECOPA_CAMPEONES',(139,1238,1242)),
)


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'copas_argentinas_runtime.h',saida)
    for nome,a,b in (
        ('brasil_regional.h','#include "copa_argentina_runtime.h"','#include "copa_argentina_runtime.h"\n#include "copas_argentinas_runtime.h"'),
        ('brasil_regional.h','  ca_tick(year,day);','  ca_tick(year,day);\n  arg_copas_tick(year,day);'),
        ('fl26swiss.c','static int ca_ativa(void);',
         'static int arg_copas_ativas(void);\nstatic uint32_t arg_copas_campeao(uint16_t rid,int ano);\nstatic int ca_ativa(void);'),
        ('fl26swiss.c','  if (reg==59 && ca_ativa()) return ca_campeao(orc_cal_year());',
         '  if (reg==59 && ca_ativa()) return ca_campeao(orc_cal_year());\n'
         '  if ((reg==92 || (reg>=64123 && reg<=64125)) && arg_copas_ativas()) return arg_copas_campeao(reg,orc_cal_year());'),
        ('fl26swiss.c','    if (cs->reg==UR_SUPER && ur_copas_ativas()) continue;',
         '    if (cs->reg==UR_SUPER && ur_copas_ativas()) continue;\n'
         '    if (cs->reg==ARG_SUPER && arg_copas_ativas()) continue;'),
        ('fl26swiss.c','  if (ca_propria((uint16_t)reg)) return 0;',
         '  if (ca_propria((uint16_t)reg)) return 0;\n'
         '  if ((reg==ARG_SUPER || (reg>=ARG_TROFEO && reg<=ARG_RECOPA)) && arg_copas_ativas()) return 0;'),
        ('brasil_engine.h','{2078,2078,2078,2078}}',
         '{2078,2078,2078,2078},{92},{64123,64123},{64124},{64125,64125,64125}}'),
        ('brasil_engine.h','{51,52,53,54},{51,52,53,54}}',
         '{51,52,53,54},{51,52,53,54},{54},{53,54},{54},{52,53,54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+19 && lpf_campo_ativo()) return LPF_CL;',
         '  if (cp==BR_LOCAL_CP+19 && lpf_campo_ativo()) return LPF_CL;\n'
         '  if (cp>=BR_LOCAL_CP+20 && cp<=BR_LOCAL_CP+23 && arg_copas_ativas())\n'
         '    return cp==BR_LOCAL_CP+20?ARG_SUPER:ARG_TROFEO+cp-(BR_LOCAL_CP+21);'),
        ('brasil_engine.h','  if (reg==LPF_CL && lpf_campo_ativo()) return BR_LOCAL_CP+19;',
         '  if (reg==LPF_CL && lpf_campo_ativo()) return BR_LOCAL_CP+19;\n'
         '  if (reg==ARG_SUPER && arg_copas_ativas()) return BR_LOCAL_CP+20;\n'
         '  if (reg>=ARG_TROFEO && reg<=ARG_RECOPA && arg_copas_ativas()) return BR_LOCAL_CP+21+reg-ARG_TROFEO;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+19)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+23)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5,7,4,4};',
         'paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5,7,4,4,1,2,1,3};'),
        ('liga_profesional_runtime.h','  if (!ap || !cl || n!=2) return;',
         '  if (!ap || !cl) return;'),
        ('liga_profesional_runtime.h','  fecho[4]=quedas[0];fecho[5]=quedas[1];',
         '  if (n==2) {fecho[4]=quedas[0];fecho[5]=quedas[1];}'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    for rid,nome in ((92,'Supercopa Argentina'),*((r,n) for _,r,n,_,_ in COPAS)):
        ls.extend((f'lphase {rid} {rid} 2',f'lpname {rid} {nome}'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    tabs={k:index(db/(k+'.bin'),k) for k in ('Competition','CompetitionRegulation','CompetitionEntry')}
    comps,regs,entries=(tabs[k] for k in ('Competition','CompetitionRegulation','CompetitionEntry'))
    modelo,=sorted((v for v in entries.values() if cid(v,8,11)==79),key=lambda x:x[9])[:1]
    ref=index(db/'Team.bin','Team').keys();maior=max(entries)
    for categoria,rid,nome,cod,times in COPAS:
        check(categoria not in comps and rid not in regs and set(times)<=ref,'Inscrição ou RIDs da Argentina divergentes')
        item=bytearray(comps[79]);item[5],item[7]=categoria&255,categoria>>8
        item[8:36]=cod.encode().ljust(28,b'\0');comps[categoria]=bytes(item)
        r=bytearray(regs[92]);r[:8]=struct.pack('<4H',0,rid,0,0)
        r[8],r[2320]=categoria&255,categoria>>8;r[11]=(r[11]&192)|len(times)
        r[20:135]=nome.encode().ljust(115,b'\0');regs[rid]=bytes(r)
        for i,t in enumerate(times,1):
            maior+=1;row=bytearray(modelo);struct.pack_into('<II',row,0,t,maior)
            row[8],row[11]=categoria&255,categoria>>8;row[9]=i;entries[maior]=bytes(row)
    for p in db.glob('*.bin'):
        if rows:=tabs.get(p.stem):
            (dest/p.name).write_bytes(empacotar(p,[rows[k] for k in sorted(rows)]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def publicar(candidata,palco,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    check(cfg[1].read_bytes()==raw and receita(raw)==novo,'Receita de publicação divergente')
    validate(m,palco)
    n='fl26brasil.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),'Composição anterior divergente')
    dados=dict.fromkeys(cfg,novo)
    dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()))
    for tabela in ('Competition.bin','CompetitionRegulation.bin','CompetitionEntry.bin'):
        dados[table_dir(m)/tabela]=(table_dir(palco)/tabela).read_bytes()
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_copas_argentinas.py',fonte],
                         text=True,encoding='utf8',capture_output=True,check=True)
    rel={'competicoes':[(79,92,'Supercopa Argentina','ARG_SUPERCOPA',(1238,2726)),*COPAS],
         'fontes':{'regulamento':EDICAO['fontes']['regulamento'],
                   'supercopa':'https://www.afa.com.ar/es/posts/estudiantes-de-la-plata-se-consagro-campeon-de-la-supercopa-argentina-tras-vencer-a-independiente-rivadavia',
                   'internacional':'https://www.afa.com.ar/es/posts/supercopa-internacional-estudiantes-y-rosario-central-se-enfrentan-en-la-definicion-por-el-titulo',
                   'trofeo':'https://www.ligaprofesional.ar/?p=85471'},
         'limites':['Janelas da Recopa e Supercopas de 2027 são provisórias. A Recopa estreia em 2027.',
                    'O Trofeo de 2026 aguarda a final do Clausura. O campo no editor é de referência.',
                    'As sedes e o fluxo de pênaltis diretos da Recopa exigem homologação. Empate total aguarda apuração do Fair Play.'],
         'controles':conferir(fonte/n,novo),'replay':teste.stdout.splitlines(),
         'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}}
    p=candidata/'Conferencia/ordem2/copas-argentinas.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true');p.add_argument('--publicar',nargs=2,type=Path)
    a=p.parse_args()
    if a.publicar:
        print(publicar(a.anterior.resolve(strict=True),a.saida.resolve(strict=True),*a.publicar))
    else:
        montar(a.anterior,a.saida) if a.banco else compor(a.anterior,a.saida)
