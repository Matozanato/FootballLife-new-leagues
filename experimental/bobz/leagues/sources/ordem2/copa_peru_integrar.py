"""Gera as grades da Copa Perú e compõe seus leitores sobre a Liga3."""
import argparse
from pathlib import Path
import shutil
import subprocess

from abertura import check
from caliente_integrar import DIR, ZIG, dia
from copa_peru import chave
from copa_peru_banco import faixas
from copa_peru_clubes import IDS


def cabecalho():
    def nums(ns):return '{'+','.join(map(str,ns))+'}'
    ordem,_,fases=chave()
    rank={v:i for i,v in enumerate(ordem)}
    pref={}
    for fase in fases[:2]:
        for ida,volta in fase:
            _,a,b,*_=ida
            alto=min((a,b),key=rank.__getitem__)
            ida_em_casa=alto==a
            check(pref.setdefault(alto,ida_em_casa)==ida_em_casa,'Localia mudou após a primeira escolha')
    lista=list(IDS.values())
    blocos=faixas()
    s=['static const uint32_t cperu_ids[50]='+nums(lista)+';',
       'static const uint16_t cperu_abertura[6]='+nums(min(j[2] for j in bloco) for bloco in blocos)+';',
       'static const uint32_t cperu_preferiu_ida[]='+nums(IDS[n] for n,v in pref.items() if v)+';',
       'static const uint8_t cperu_pares[6][13][2]={']
    for g in blocos:s.append('  {'+','.join(nums((lista.index(a),lista.index(b))) for a,b,*_ in g)+'},')
    s+=['};','static const uint16_t cperu_cal[5][3]={']
    datas=[]
    for f in fases:
        ds=[(dia(s[0][0]),dia(s[1][0]) if len(s)==2 else 0) for s in f]
        datas.append(ds)
        s.append('  '+nums((min(a for a,b in ds),min(b for a,b in ds),max(max(p) for p in ds)+3))+',')
    s+=['};','static const uint16_t cperu_datas[5][16][2]={']
    s.extend('  {'+','.join(nums(d) for d in f)+'},' for f in datas)
    return '\n'.join((*s,'};',''))


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.o','*.lib'))
    for nome in ('copa_peru_runtime.h','copa_peru_menu.h'):
        shutil.copy2(DIR/nome,saida/nome)
    (saida/'copa_peru_2026.h').write_text(cabecalho(),'utf8')
    mudancas={'brasil_regional.h':[
        ('#include "liga3_runtime.h"','#include "liga3_runtime.h"\n#include "copa_peru_runtime.h"'),
        ('  liga3_tick(year,day);','  liga3_tick(year,day);\n  cperu_tick(year,day);')],
        'fl26swiss.c':[
            ('#include "ofi_b_menu.h"','#include "ofi_b_menu.h"\n#include "copa_peru_menu.h"'),
            ('  if (trfa_field(comp)) return &trfa_menu;','  if (trfa_field(comp)) return &trfa_menu;\n'
             '  if (comp==CPERU_CID && cperu_ativo() && br_reg_matches(CPERU_REG,orc_cal_year(),NULL)) return &cperu_menu;'),
            ('  if (cfg==&trfa_menu) return trfa_tables();','  if (cfg==&trfa_menu) return trfa_tables();\n'
             '  if (cfg==&cperu_menu) return cperu_classificacao();'),
            ('    else if (br_group_config) {','    else if (br_group_config==&cperu_menu)\n'
             '      nm=pg_grp[g]?"Tabla única · 26 a 50":"Tabla única · 1 a 25";\n'
             '    else if (br_group_config) {'),
            ('  if (cfg && cfg!=&trfa_menu && cfg!=&ofib_menu) br_stats_menu(menu, cfg->league);',
             '  if (cfg && cfg!=&trfa_menu && cfg!=&ofib_menu && cfg!=&cperu_menu) br_stats_menu(menu, cfg->league);'),
            ('  if (liga3_proprio((uint16_t)reg) && reg!=liga3_registrando) return 0;',
             '  if (liga3_proprio((uint16_t)reg) && reg!=liga3_registrando) return 0;\n'
             '  if (cperu_proprio((uint16_t)reg) && reg!=cperu_registrando) return 0;')]}
    for nome,trocas in mudancas.items():
        path=saida/nome
        s=path.read_text('utf8')
        for a,b in trocas:
            check(s.count(a)==1,'Ponto de composição divergente '+a)
            s=s.replace(a,b)
        path.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('saida',type=Path)
    a=p.parse_args()
    compor(a.anterior.resolve(strict=True),a.saida.resolve())
