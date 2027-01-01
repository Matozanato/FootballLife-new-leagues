"""Integra a Copa de la Liga e seu par de regulamentos na candidata."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from caliente_integrar import ZIG
from caliente_publicar import conferir, gravar
from equador_2027_integrar import FONTES
from pacena import empacotar

DIR=Path(__file__).resolve().parent
CID,GRUPOS,CHAVE=839,63102,64126
CAMPO=((1907,73479,73483,73488),(2659,5458,73478,73484),
       (2658,73480,73482,73481),(73485,73489,73487,73486))
DIAS=(128,132,136,140,144,148)


def diretivas():
    g=[GRUPOS,0x300|16,6,48]
    rodadas=(((0,3),(1,2)),((2,0),(3,1)),((0,1),(2,3)))
    for r in range(6):
        for grupo in CAMPO:
            for a,b in rodadas[r%3]:
                g.extend((r+1,grupo[b if r>=3 else a],grupo[a if r>=3 else b]))
    regra=[GRUPOS,CHAVE,2027,1,DIAS[0],48,4,3]
    for grupo in CAMPO:regra.extend((4,*grupo))
    regra.extend((152,157,4,1,258,257,2,513,770,769,514,
                  162,167,2,32769,32771,32770,32772,172,177,1,32769,32770))
    return g,regra


def receita(raw):
    g,regra=diretivas();ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('league 341 ')]
    check(' lcup=' not in ls[i],'Vínculo da LigaPro já existe')
    ls[i]=ls[i].replace(' name=',f' lcup={GRUPOS} lcuptop=224 lcuplow=0 lcupn=16 name=')
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    ls[i]+=' '+' '.join(map(str,(GRUPOS,6,*DIAS)))
    ls.extend(('xline fl26_swiss_brgrid '+' '.join(map(str,g)),
               'xline fl26_swiss_brregional '+' '.join(map(str,regra)),
               f'lphase {GRUPOS} {CHAVE} 2',f'lpname {CHAVE} Fase final de la Copa de la Liga'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    tabs={n:index(db/(n+'.bin'),n) for n in ('Competition','CompetitionRegulation','CompetitionEntry')}
    co,r,e=tabs.values();campo=[i for g in CAMPO for i in g]
    check(CID not in co and not {GRUPOS,CHAVE}&r.keys() and len(set(campo))==16,'Reserva ou campo divergente')
    check(set(campo)=={u32(v,0) for v in e.values() if cid(v,8,11)==227},'O campo referência da Série A mudou')
    comp=bytearray(co[437]);comp[5],comp[7]=CID&255,CID>>8
    comp[8:]=b'ECU_LIGAPRO_CUP'.ljust(len(comp)-8,b'\0');co[CID]=bytes(comp)
    for rid,modelo,n in ((GRUPOS,23552,16),(CHAVE,24576,8)):
        row=bytearray(r[modelo]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|n
        row[20:135]=b'Copa de la Liga Ecuador'.ljust(115,b'\0');r[rid]=bytes(row)
    maior=max(e)
    ref=next(v for v in e.values() if cid(v,8,11)==437)
    for i,clube in enumerate(campo,1):
        row=bytearray(ref);struct.pack_into('<II',row,0,clube,maior+i)
        row[8],row[11],row[9]=CID&255,CID>>8,i;e[maior+i]=bytes(row)
    for p in db.glob('*.bin'):
        if p.stem in tabs:(dest/p.name).write_bytes(empacotar(p,[tabs[p.stem][i] for i in sorted(tabs[p.stem])]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_liga_ec_runtime.h',saida)
    for nome,a,b in (
        ('brasil_regional.h','#include "copa_chile_liga.h"','#include "copa_chile_liga.h"\n#include "copa_liga_ec_runtime.h"'),
        ('brasil_regional.h','  if (reg==CH_COPA_GRUPO) {',
         '  if (reg==ECL_GRUPOS) return !ecl_registrando;\n  if (reg==CH_COPA_GRUPO) {'),
        ('brasil_regional.h','  if (ch_config(cfg)) return',
         '  if (ecl_config(cfg)) return ecl_campo(cfg,year,games);\n  if (ch_config(cfg)) return'),
        ('brasil_regional.h','!(sb || (v[0]==CH_B',
         '!(sb || (v[0]==ECL_GRUPOS && v[1]==ECL_CHAVE && v[2]>=2027 && v[3]==1 && v[5]==48 && v[6]==4 && v[7]==3) || (v[0]==CH_B'),
        ('brasil_regional.h','  if(ch_config(config)){\n    uint32_t best[4];',
         '  if(ecl_config(config)) return ecl_tabelas(config,year,groups,overall,1);\n  if(ch_config(config)){\n    uint32_t best[4];'),
        ('brasil_regional.h','  if(reg==CH_COPA_GRUPO)for',
         '  if(reg==ECL_GRUPOS)for(int i=0;i<brreg_count;i++)if(ecl_config(brreg+i))return ECL_CHAVE;\n  if(reg==CH_COPA_GRUPO)for'),
        ('brasil_regional.h','    if(ch_config(config)){\n      if(games)',
         '    if(ecl_config(config)){\n'
         '      if(games){ecl_dia=-1;if(games!=config->games || played!=games)continue;}\n'
         '      else {\n        if(day>config->first)continue;\n'
         '        if(year!=ecl_ano || day!=ecl_dia || g_timeline!=ecl_timeline)config->opening=0;\n      }\n    }\n'
         '    if(ch_config(config)){\n      if(games)'),
        ('brasil_regional.h','      if(ch_config(config)){ch_registering',
         '      if(ecl_config(config)){ecl_registrando=1;ecl_ano=year;ecl_dia=day;ecl_timeline=g_timeline;}\n'
         '      if(ch_config(config)){ch_registering'),
        ('brasil_regional.h','      if(ch_config(config))ch_registering=0;',
         '      if(ecl_config(config))ecl_registrando=0;\n      if(ch_config(config))ch_registering=0;'),
        ('brasil_regional.h','          uint32_t champion;\n          uint32_t primera_c[7];',
         '          if (ecl_config(config)) {\n'
         '            uint32_t w,l;\n'
         '            if (brreg_results(config,r,&w,&l)) {const uint32_t t[]={w>>14,l>>14};chsc_reter(ECL_CHAVE,t,2);}\n'
         '          }\n          uint32_t champion;\n          uint32_t primera_c[7];'),
        ('fl26swiss.c','      brreg_tables(cfg,orc_cal_year(),ranks,all)!=(int)total)',
         '      (ecl_config(cfg)?ecl_tabelas(cfg,orc_cal_year(),ranks,all,0):brreg_tables(cfg,orc_cal_year(),ranks,all))!=(int)total)'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Composição da Copa de la Liga divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def publicar(candidata,palco,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    n='fl26brasil.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    existente=all(a==b or a.startswith(b'game ') and b.startswith(b'game ')
                  for a,b in zip(raw.splitlines(),novo.splitlines())) and len(raw.splitlines())==len(novo.splitlines())
    if existente:novo=raw
    check(cfg[1].read_bytes()==raw and (existente or receita(raw)==novo)
          and all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),
          'Composição anterior divergente')
    if raw==novo:validate(m)
    else:validate(m,palco)
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_copa_liga_ec.py',fonte],text=True,
                         encoding='utf8',capture_output=True,check=True)
    dados=dict.fromkeys(cfg,novo)
    dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()))
    if raw!=novo:
        for n in ('Competition.bin','CompetitionRegulation.bin','CompetitionEntry.bin'):
            dados[table_dir(m)/n]=(table_dir(palco)/n).read_bytes()
    rel={'cid':CID,'rids':[GRUPOS,CHAVE],'campo_referencia':CAMPO,'replay':teste.stdout.splitlines(),
         'controles':conferir(fonte/'fl26brasil.dll',novo),'fontes':FONTES,
         'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()},
         'limites':['Campo vivo da Série A. Os quatro grupos, seis partidas por clube e cruzamentos são provisórios até o sorteio e as bases oficiais.',
                    'LDU–Católica e IDV–Aucas seguem os exemplos anunciados. Barcelona–Emelec e Macará–Técnico são escolhas da candidata quando ambos estão inscritos.',
                    'Campeão e vice ficam na tabela retida. Alocação da vaga Sul-Americana cabe à Ordem 3.']}
    dados[candidata/'Conferencia/ordem2/copa-liga-equador.json']=(json.dumps(rel,ensure_ascii=False,indent=1)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destino',type=Path)
    sel=p.add_mutually_exclusive_group(required=True)
    sel.add_argument('--fontes',type=Path);sel.add_argument('--banco',type=Path);sel.add_argument('--publicar',nargs=3,type=Path)
    a=p.parse_args();d=a.destino.resolve()
    if a.fontes:compor(a.fontes.resolve(strict=True),d)
    elif a.banco:montar(a.banco.resolve(strict=True)/'SiderAddons/livecpk/_FL26Brasil',d)
    else:print(publicar(d,*(v.resolve(strict=True) for v in a.publicar)))
