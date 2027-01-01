"""Liga os resultados locais aos campos da mesma edição da Copa Perú."""
import argparse
from ctypes import POINTER, WinDLL, c_int, c_uint32
from hashlib import sha256
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

from abertura import check
from caliente_integrar import DIR, PROJECT, ZIG, dia
from copa_peru import EDICAO
from copa_peru_clubes import IDS
from copa_peru_local import CHAVES, PROVINCIAS, QUADRANGULAR, LOC, SOC, ayacucho
from copa_peru_locais_clubes import configuracao_ayacucho

sys.path[:0]=[str(DIR/'regional'),str(DIR/'uruguai')]
from metro_capacidade import leitor, preservar_grade_nativa, testar_leitor
from test_nativo import preparar_fonte
from promocional_virada import gravar


def potes():
    pares={}
    for t,(d,p,_) in EDICAO['clubes'].items():
        pares.setdefault(d,{})[p]=IDS[t]-79100
    check(len(pares)==25 and all(set(p)=={1,2} for p in pares.values()),'Potes de referência incompletos')
    v=[0]*50
    for p in pares.values():
        v[p[1]]=p[2]+1
    return v


def compor(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for nome in ('copa_peru_locais_runtime.h','copa_peru_tacna_runtime.h'):
        shutil.copy2(DIR/nome,fonte)
    (fonte/'copa_peru_potes.h').write_text('static const uint8_t pe_local_potes[50]={'+
                                         ','.join(map(str,potes()))+'};\n','utf8')
    for nome,alteracoes in (
        ('copa_peru_runtime.h',[
            ('static const uint8_t cperu_kind[]={50,51,52,53,54};',
             'static const uint8_t cperu_kind[]={50,51,52,53,54};\n'
             'static void cperu_listar(uint16_t,const uint32_t*,unsigned);\n'
             '#include "copa_peru_locais_runtime.h"\n#include "copa_peru_tacna_runtime.h"',1),
            ('pe_inf_copa_time(ano,','pe_local_time(ano,',3),
            (' || !cperu_ativo()) return;',' || !cperu_ativo() || !pe_local_abrir_nacional(ano)) return;',1),
        ]),
        ('brasil_regional.h',[
            ('  cperu_tick(year,day);','  pe_local_tick(year,day);\n  pe_tacna_tick(year,day);\n  cperu_tick(year,day);',1),
            ('  if (year < config->first_year) return 0;',
             '  int local=pe_local_regulamento(0,config->league);\n'
             '  if (year < config->first_year || (local && year!=config->first_year)) return 0;',1),
            ('static int brreg_in_year(const brreg_t* config, int year)\n{',
             'static int pe_local_regulamento(int ano,uint16_t r);\n'
             'static int brreg_in_year(const brreg_t* config, int year)\n{',1),
            ('(fl27_new_league(v[0]) && v[1] == v[0] + 1024u && v[3] == BRREG_STATE)',
             '(fl27_new_league(v[0]) && v[1] == v[0] + 1024u &&\n'
             '         (v[3] == BRREG_STATE || (v[3]==BRREG_DIRECT && v[5]==0 && v[6]==1)))',1),
            ('    if (games != config->games || played != games) continue;',
             '    unsigned expected=config->games;\n'
             '    if (config->league==METRO_LIGA && config->cup==METRO_REDUCIDO) {\n'
             '      unsigned char* r=get_rec(METRO_LIGA);\n'
             '      unsigned n=r?rec_count(r):0;\n'
             '      if (n<20 || n>METRO_MAX) continue;\n'
             '      expected=n*(n-1);\n    }\n'
             '    if (games != expected || played != games) continue;',1),
        ]),
        ('fl26swiss.c',[
            ('#define BR_LEAGUE_CALENDARS 256','#define BR_LEAGUE_CALENDARS 272',1),
            ('  if (cperu_proprio((uint16_t)reg) && reg!=cperu_registrando) return 0;',
             '  if ((cperu_proprio((uint16_t)reg) || pe_local_regulamento(0,(uint16_t)reg) ||\n'
             '       (pe_tacna_ativo() && (reg==PE_TACNA_GRUPO || reg==PE_TACNA_FINAL ||\n'
             '        (reg==PE_TACNA_PRELIM && orc_cal_year()!=2026))) || (reg==63015 && orc_cal_year()!=2026)) &&\n'
             '      reg!=cperu_registrando) return 0;',1),
            ('  if (rid==65518 || rid==65519) return 550;',
             '  if (rid==PE_LOCAL_NACIONAL || rid==PE_LOCAL_NACIONAL+1) return 390;\n'
             '  if (rid==65518 || rid==65519) return 550;',1),
        ]),
    ):
        p=fonte/nome;s=p.read_text('utf8')
        for a,b,n in alteracoes:
            check(s.count(a)==n,'Ponto de integração divergente em '+nome+': '+a);s=s.replace(a,b)
        p.write_text(s,'utf8')
    preservar_grade_nativa(fonte)
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_repescagem(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    p=fonte/'brasil_regional.h'
    s=p.read_text('utf8')
    alteracoes=(
        ('#define BRREG_GROUP_TOP_FOUR 0xa000u',
         '#define BRREG_GROUP_TOP_FOUR 0xa000u\n#define BRREG_BEST_LOSER 0xb000u'),
        ('  if (src == BRREG_OVERALL && config->active >= BRREG_STATE) {',
         '  if (src == BRREG_BEST_LOSER)\n'
         '    return phase == 1 && config->active == BRREG_DIRECT && config->phases[0].second &&\n'
         '           index <= config->phases[0].count;\n'
         '  if (src == BRREG_OVERALL && config->active >= BRREG_STATE) {'),
        ('    case BRREG_LOSER: return losers[rank];',
         '    case BRREG_LOSER: return losers[rank];\n'
         '    case BRREG_BEST_LOSER: {\n'
         '      br_row_t rows[BRREG_TIES];\n'
         '      unsigned n = config->phases[0].count;\n'
         '      if (!losers || rank >= n) return 0;\n'
         '      for (unsigned i = 0; i < n; i++) {\n'
         '        if (!(losers[i] >> 14)) return 0;\n'
         '        rows[i] = (br_row_t){.club = losers[i], .pos = (int)i};\n'
         '      }\n'
         '      const uint8_t kind = brreg_kind[BRREG_PHASES - config->nphases];\n'
         '      br_count(rows, n, &config->cup, 1, config->year, config->cup, &kind, 1, 1);\n'
         '      for (unsigned i = 0; i < n; i++) if (rows[i].played != 2) return 0;\n'
         '      br_sort(rows, n);\n'
         '      return rows[rank].club;\n'
         '    }'),
    )
    for a,b in alteracoes:
        check(s.count(a)==1,'Ponto de integração da repescagem divergente: '+a)
        s=s.replace(a,b)
    p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_liga_final(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
    p=fonte/'brasil_regional.h'
    s=p.read_text('utf8')
    alteracoes=(
        ('#define BRREG_SEMI_TABLE 0x20000u',
         '#define BRREG_SEMI_TABLE 0x20000u\n#define BRREG_FINAL_FEED 0x40000u'),
        ('BRREG_MARANHAO_CAMPAIGN | BRREG_SEMI_TABLE)) ||',
         'BRREG_MARANHAO_CAMPAIGN | BRREG_SEMI_TABLE | BRREG_FINAL_FEED)) ||\n'
         '        ((flags & BRREG_FINAL_FEED) && (!fl27_new_league(config.league) ||\n'
         '          config.active!=BRREG_DIRECT || i+1!=config.nphases || !second ||\n'
         '          (ties!=3 && ties!=4) || (!i && count!=(int)(2*ties)))) ||'),
        ('(config.active != BRREG_DROP && last_round != 1)) return 0;',
         '(config.active != BRREG_DROP && last_round != 1 &&\n'
         '         !(config.phases[config.nphases-1].flags & BRREG_FINAL_FEED))) return 0;'),
        ('          if (config->active == BRREG_DROP) {',
         '          if (config->phases[r].flags & BRREG_FINAL_FEED) {\n'
         '            config->done=brreg_results(config,r,NULL,NULL);\n'
         '            continue;\n'
         '          }\n'
         '          if (config->active == BRREG_DROP) {'),
        ('      int latest = r + 1 < config->nphases ? config->phases[r + 1].first - 1 : 364;',
         '      int latest = r + 1 < config->nphases ? config->phases[r + 1].first - 1 : 364;\n'
         '      if (stage->flags & BRREG_FINAL_FEED) {\n'
         '        latest=pe_local_prazo_preliminar(config->league,year)-1;\n'
         '        if (latest<stage->second) break;\n'
         '      }'),
    )
    for a,b in alteracoes:
        check(s.count(a)==1,'Ponto de integração da liga final divergente: '+a)
        s=s.replace(a,b)
    p.write_text(s,'utf8')
    p=fonte/'fl26swiss.c';s=p.read_text('utf8')
    for name in ('LPH_MAX','LPN_MAX'):
        a=f'#define {name} 256'
        check(s.count(a)==1,f'Limite {name} não localizado')
        s=s.replace(a,f'#define {name} 384')
    marca='#define LPN_TEXT0 0x3a2fd00u'
    check(s.count(marca)==1,'Faixa de nomes de fases não localizada')
    s=s.replace(marca,marca+'\n_Static_assert(LPN_TEXT0 + LPN_MAX <= PPO_TEXT, "phase label capacity");')
    cal='static unsigned g_br_cal_count;'
    check(s.count(cal)==1,'Calendário da liga final não localizado')
    p.write_text(s.replace(cal,cal+'\n\nstatic unsigned pe_local_data_liga(uint16_t rid,unsigned rodadas)\n'
        '{\n'
        '  for (unsigned i=0;i<g_br_cal_count;i++)\n'
        '    if (g_br_cal[i].reg==rid && g_br_cal[i].count==rodadas) return g_br_cal[i].day[0];\n'
        '  return 0;\n'
        '}'), 'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_campos_grandes(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    for a,b in (
        ('#define BRREG_TIES 8','#define BRREG_TIES 16'),
        ('  if (!v || n < 8 ||\n      !(sb ||',
         '  const int peru=v && n>=8 && v[0]>=63033 && v[0]<63057 && v[1]==v[0]+1024u &&\n'
         '                 (v[3]==BRREG_STATE || v[3]==BRREG_DIRECT);\n'
         '  if (!v || n < 8 ||\n      !(sb ||'),
        ('v[6]>4 && !sb &&','v[6]>4 && !peru && !sb &&'),
        ('!ties || ties > BRREG_TIES ||','!ties || ties > (peru ? BRREG_TIES : 8) ||'),
    ):
        check(s.count(a)==1,'Ponto de integração dos campos maiores divergente: '+a)
        s=s.replace(a,b)
    p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_quadrangular_repescagem(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    for a,b in (
        ('#define BRREG_FINAL_FEED 0x40000u',
         '#define BRREG_FINAL_FEED 0x40000u\n#define BRREG_FINAL_WILDCARD 0x80000u\n'
         '#define BRREG_FINAL_SLOT 0x300000u'),
        ('BRREG_SEMI_TABLE | BRREG_FINAL_FEED)) ||',
         'BRREG_SEMI_TABLE | BRREG_FINAL_FEED | BRREG_FINAL_WILDCARD | BRREG_FINAL_SLOT)) ||\n'
         '        ((flags & BRREG_FINAL_SLOT) && !(flags & BRREG_FINAL_WILDCARD)) ||\n'
         '        ((flags & BRREG_FINAL_WILDCARD) && (!peru || !(flags & BRREG_FINAL_FEED) ||\n'
         '          i!=0 || ties!=3 || count!=6)) ||'),
    ):
        check(s.count(a)==1,'Ponto de integração da repescagem divergente: '+a)
        s=s.replace(a,b)
    p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_grupos_finais(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    a='  if (!v || n < 8 ||\n      !(sb ||'
    b=('  const int peru_tabela=v && n>=8 && v[0]>=63033 && v[0]<63057 && v[1]==v[0] &&\n'
       '                        v[3]==BRREG_TABLE;\n'
       '  if (!v || n < 8 ||\n      !(peru_tabela || sb ||')
    check(s.count(a)==1,'Registrador de tabelas da Copa Perú divergente')
    s=s.replace(a,b).replace('v[6]>4 && !peru &&', 'v[6]>4 && !peru_tabela && !peru &&')
    p.write_text('#define PE_GRUPOS_FINAIS\n'+s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_repescagem_encadeada(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    for a,b in (
        ('#define BRREG_PHASES 5','#define BRREG_PHASES 6'),
        ('{0x30, 0x32, 0x33, 0x34, 0x35};','{0x2f, 0x30, 0x32, 0x33, 0x34, 0x35};'),
        ('v[7] > BRREG_PHASES)','v[7] > (peru ? BRREG_PHASES : 5))'),
        ('#define BRREG_BEST_LOSER 0xb000u',
         '#define BRREG_BEST_LOSER 0xb000u\n#define BRREG_EARLY_WINNER 0xc000u'),
        ('  if (src == BRREG_BEST_LOSER)\n'
         '    return phase == 1 && config->active == BRREG_DIRECT && config->phases[0].second &&\n'
         '           index <= config->phases[0].count;',
         '  if (src == BRREG_EARLY_WINNER || src == BRREG_BEST_LOSER) {\n'
         '    unsigned f=index>>5, rank=index&31u;\n'
         '    if (src==BRREG_BEST_LOSER && phase==1 && !f && config->active==BRREG_DIRECT)\n'
         '      return config->phases[0].second && rank && rank<=config->phases[0].count;\n'
         '    return config->league>=63033 && config->league<63057 &&\n'
         '           (config->active==BRREG_DIRECT || config->active==BRREG_STATE) &&\n'
         '           f<(unsigned)phase && rank && rank<=config->phases[f].count &&\n'
         '           (src==BRREG_EARLY_WINNER || config->phases[f].second);\n'
         '  }'),
        ('static uint32_t brreg_seed(unsigned code,',
         'static uint8_t brreg_phase_kind(const brreg_t*,int);\n'
         'static int brreg_results(const brreg_t*,int,uint32_t*,uint32_t*);\n\n'
         'static uint32_t brreg_seed(unsigned code,'),
        ('    case BRREG_BEST_LOSER: {\n      br_row_t rows[BRREG_TIES];\n'
         '      unsigned n = config->phases[0].count;\n      if (!losers || rank >= n) return 0;',
         '    case BRREG_EARLY_WINNER: {\n'
         '      uint32_t prior[BRREG_TIES];unsigned f=(code&255u)>>5;\n'
         '      return brreg_results(config,f,prior,NULL)?prior[rank&31u]:0;\n'
         '    }\n'
         '    case BRREG_BEST_LOSER: {\n'
         '      br_row_t rows[BRREG_TIES];\n'
         '      uint32_t eliminados[BRREG_TIES];\n'
         '      unsigned f=(code&255u)>>5;\n'
         '      unsigned n=config->phases[f].count;\n'
         '      rank&=31u;\n'
         '      if (rank>=n || !brreg_results(config,f,NULL,eliminados)) return 0;\n'
         '      losers=eliminados;'),
        ('      const uint8_t kind = brreg_kind[BRREG_PHASES - config->nphases];',
         '      const uint8_t kind=brreg_phase_kind(config,f);'),
    ):
        check(s.count(a)==1,'Ponto de integração das séries encadeadas divergente: '+a)
        s=s.replace(a,b)
    p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_vagas_locais(origem,fonte,distritais=False):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
    p=fonte/'brasil_regional.h'
    define='#define PE_FINAIS_DISTRITAIS\n' if distritais else '#define PE_VAGAS_LOCAIS\n'
    p.write_text(define+p.read_text('utf8'),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_segundos_grupos(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    for a,b in (
        ('#define BRREG_EARLY_WINNER 0xc000u',
         '#define BRREG_EARLY_WINNER 0xc000u\n#define BRREG_SECOND_MASK 0xd000u'),
        ('  if (src == BRREG_EARLY_WINNER || src == BRREG_BEST_LOSER) {',
         '  if (src==BRREG_SECOND_MASK) {\n'
         '    if (phase || config->active!=BRREG_STATE || config->league<63033 || config->league>=63057 ||\n'
         '        (index>>config->ngroups) || !(index & (index-1u))) return 0;\n'
         '    unsigned size=0;\n'
         '    for (int g=0;g<config->ngroups;g++) if (index&(1u<<g)) {\n'
         '      if (config->group_sizes[g]<2 || (size && size!=config->group_sizes[g])) return 0;\n'
         '      size=config->group_sizes[g];\n'
         '    }\n'
         '    return 1;\n'
         '  }\n'
         '  if (src == BRREG_EARLY_WINNER || src == BRREG_BEST_LOSER) {'),
        ('    case BRREG_EARLY_WINNER: {',
         '    case BRREG_SECOND_MASK: {\n'
         '      const br_row_t* best=NULL;\n'
         '      for (int g=0;g<config->ngroups;g++) if ((code&255u)&(1u<<g))\n'
         '        if (!best || br_better(&groups[g][1],best)) best=&groups[g][1];\n'
         '      return best?best->club:0;\n'
         '    }\n'
         '    case BRREG_EARLY_WINNER: {'),
    ):
        check(s.count(a)==1,'Ponto de integração da seleção de segundos divergente: '+a)
        s=s.replace(a,b)
    p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_reordenacao_grupos(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    for a,b in (
        ('#define BRREG_SECOND_MASK 0xd000u','#define BRREG_SECOND_MASK 0xd000u\n#define BRREG_SECOND_ORDER 0xe000u'),
        ('  if (src==BRREG_SECOND_MASK) {',
         '  if (src==BRREG_SECOND_ORDER) {\n'
         '    if (phase || config->active!=BRREG_STATE || config->league<63033 || config->league>=63057 ||\n'
         '        index>config->ngroups) return 0;\n'
         '    for (int g=0;g<config->ngroups;g++)\n'
         '      if (config->group_sizes[g]!=config->group_sizes[0]) return 0;\n'
         '    return 1;\n'
         '  }\n'
         '  if (src==BRREG_SECOND_MASK) {'),
        ('    case BRREG_SECOND_MASK: {',
         '    case BRREG_SECOND_ORDER: {\n'
         '      br_row_t linhas[BRREG_GROUPS];\n'
         '      for (int g=0;g<config->ngroups;g++) linhas[g]=groups[g][1];\n'
         '      br_sort(linhas,config->ngroups);\n'
         '      return linhas[rank].club;\n'
         '    }\n'
         '    case BRREG_SECOND_MASK: {'),
    ):
        check(s.count(a)==1,'Ponto de integração da campanha entre grupos divergente: '+a)
        s=s.replace(a,b)
    p.write_text(s,'utf8')
    p=fonte/'fl26swiss.c';s=p.read_text('utf8')
    a='#define BR_LEAGUE_CALENDARS 272'
    check(s.count(a)==1,'Limite de calendários não localizado')
    p.write_text(s.replace(a,'#define BR_LEAGUE_CALENDARS 304'),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_desempate_grupos(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    for a,b in (
        ('#define BRREG_FINAL_SLOT 0x300000u','#define BRREG_FINAL_SLOT 0x300000u\n#define BRREG_OPTIONAL_GROUP 0x400000u'),
        ('BRREG_FINAL_WILDCARD | BRREG_FINAL_SLOT)) ||',
         'BRREG_FINAL_WILDCARD | BRREG_FINAL_SLOT | BRREG_OPTIONAL_GROUP)) ||\n'
         '        ((flags & BRREG_OPTIONAL_GROUP) && (!peru || config.active!=BRREG_STATE ||\n'
         '          config.nphases!=1 || ties!=1 || second || flags!=BRREG_OPTIONAL_GROUP)) ||'),
        ('    if (flags & BRREG_BRONZE) {\n      if (n - p < 2)',
         '    if (flags & BRREG_OPTIONAL_GROUP) {\n'
         '      unsigned a=phase->ref[0][0],b=phase->ref[0][1];\n'
         '      if (a>=BRREG_GROUPS*256u || b!=a+1 || (a&255u)!=1) return 0;\n'
         '    }\n'
         '    if (flags & BRREG_BRONZE) {\n      if (n - p < 2)'),
        ('      if (config->cup!=733 && !brreg_tables(config, year, ranks, overall)) break;',
         '      if (config->cup!=733 && !brreg_tables(config, year, ranks, overall)) break;\n'
         '      if (stage->flags & BRREG_OPTIONAL_GROUP) {\n'
         '        const br_row_t* grupo=ranks[stage->ref[0][0]>>8];\n'
         '        if (grupo[0].pts!=grupo[1].pts) break;\n'
         '      }'),
        ('      if (stage->flags & BRREG_FINAL_FEED) {\n        latest=pe_local_prazo_preliminar',
         '      if (stage->flags & (BRREG_FINAL_FEED | BRREG_OPTIONAL_GROUP)) {\n'
         '        latest=pe_local_prazo_preliminar'),
        ('        if (latest<stage->second) break;','        if (latest<stage->first || latest<stage->second) break;'),
    ):
        check(s.count(a)==1,'Ponto de integração do desempate entre grupos divergente: '+a)
        s=s.replace(a,b)
    p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_grupos_sequenciais(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for nome in ('copa_peru_locais_runtime.h','copa_peru_grupos_runtime.h'):
        shutil.copy2(DIR/nome,fonte)
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    for a,b in (
        ('#define BRREG_SECOND_ORDER 0xe000u',
         '#define BRREG_SECOND_ORDER 0xe000u\n#define BRREG_THIRD_ORDER 0xe100u\n#define BRREG_FOURTH_ORDER 0xe200u'),
        ('  if (src==BRREG_SECOND_ORDER) {\n    if (phase || config->active!=BRREG_STATE ||',
         '  if (src>=BRREG_SECOND_ORDER && src<=BRREG_FOURTH_ORDER) {\n'
         '    unsigned pos=1+(src-BRREG_SECOND_ORDER)/256u;\n'
         '    if (phase || config->group_sizes[0]<=pos ||\n'
         '        (config->active!=BRREG_STATE && config->active!=BRREG_TABLE) ||'),
        ('    case BRREG_SECOND_ORDER: {\n      br_row_t linhas[BRREG_GROUPS];\n'
         '      for (int g=0;g<config->ngroups;g++) linhas[g]=groups[g][1];',
         '    case BRREG_SECOND_ORDER:\n    case BRREG_THIRD_ORDER:\n    case BRREG_FOURTH_ORDER: {\n'
         '      unsigned pos=1+((code&0xff00u)-BRREG_SECOND_ORDER)/256u;\n'
         '      br_row_t linhas[BRREG_GROUPS];\n'
         '      for (int g=0;g<config->ngroups;g++) linhas[g]=groups[g][pos];'),
    ):
        check(s.count(a)==1,'Ponto de integração dos grupos sequenciais divergente: '+a)
        s=s.replace(a,b)
    p.write_text('#define PE_GRUPOS_SEQUENCIAIS\n'+s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_grupos_com_chave(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for nome in ('copa_peru_locais_runtime.h','copa_peru_grupos_runtime.h'):
        shutil.copy2(DIR/nome,fonte)
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    for a,b in (
        ('#define BRREG_MAX 128','#define BRREG_MAX 144'),
        ('          config.active!=BRREG_DIRECT || i+1!=config.nphases || !second ||\n'
         '          (ties!=3 && ties!=4) || (!i && count!=(int)(2*ties)))) ||',
         '          i+1!=config.nphases || !second ||\n'
         '          !((peru && config.active==BRREG_STATE && ties==6 && config.ngroups==5) ||\n'
         '            (config.active==BRREG_DIRECT && (ties==3 || ties==4) && (i || count==(int)(2*ties)))))) ||'),
    ):
        check(s.count(a)==1,'Ponto de integração da chave entre fases divergente: '+a)
        s=s.replace(a,b)
    p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_lambayeque(origem,fonte,motor=False):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_peru_lambayeque_runtime.h',fonte)
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    a='const int peru=v && n>=8 && v[0]>=63033 && v[0]<63057 && v[1]==v[0]+1024u &&'
    check(s.count(a)==1,'Registrador das chaves peruanas divergente')
    s=s.replace(a,'const int peru=v && n>=8 && ((v[0]>=63033 && v[0]<63057) || v[0]==63063) && v[1]==v[0]+1024u &&')
    a='static int brreg_kind_results('
    check(s.count(a)==1,'Apurador regional divergente')
    s=s.replace(a,'#include "copa_peru_lambayeque_runtime.h"\n'+a)
    a=('    if (winners || losers) {\n'
       '      uint32_t winner = (stage->flags & (BRREG_POINTS | BRREG_AGGREGATE)) ? brreg_advantage(slot, stage->flags) : 0;\n'
       '      if (!(stage->flags & (BRREG_POINTS | BRREG_AGGREGATE)) && !brreg_score_winner(slot, &winner)) return 0;')
    check(s.count(a)==1,'Escolha do vencedor regional divergente')
    s=s.replace(a,'''    int lamb=(config->league==PE_LAMB_LIGA && config->cup==PE_LAMB_CHAVE &&
              config->year==2026 && stage->second);
    if (winners || losers || lamb) {
      uint32_t winner=0;
      if (lamb) {
        if (!pe_lamb_resultado(slot,&winner)) return 0;
      } else if (stage->flags & (BRREG_POINTS | BRREG_AGGREGATE)) {
        winner=brreg_advantage(slot,stage->flags);
      } else if (!brreg_score_winner(slot,&winner)) return 0;''')
    p.write_text(s,'utf8')
    if motor:
        shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
        for nome,substituicoes in (
            ('fl26swiss.c',(
                ('#include "brasil_engine.h"',
                 '#define PE_LAMBAYEQUE_MOTOR\nstatic int pe_lamb_motor_ativo;\n#include "brasil_engine.h"'),
                ('/* lab 18/11/2026: Classif. por gols / assistencias',
                 '#include "copa_peru_lambayeque_motor.h"\n/* lab 18/11/2026: Classif. por gols / assistencias'),
                ('  if (g_br_catalog_count) brazil_layer_menu(base);',
                 '  if (g_br_catalog_count) brazil_layer_menu(base);\n  pe_lamb_instalar(base);'),
            )),
            ('brasil_regional.h',(
                ('  if(reg==72)return sp_defer(orc_cal_year());',
                 '  if (reg==63063 && !pe_lamb_motor_ativo) return 1;\n  if(reg==72)return sp_defer(orc_cal_year());'),
                ('    if (!brreg_in_year(config, year)) continue;\n    if(co_config(config)',
                 '    if (!brreg_in_year(config, year) || (config->league==PE_LAMB_LIGA && !pe_lamb_motor_ativo)) continue;\n    if(co_config(config)'),
            )),
            ('copa_peru_locais_runtime.h',(
                ('    if (p->ano!=ano || p->destino!=destino) continue;',
                 '    if (p->ano!=ano || p->destino!=destino || (p->origem==63063 && !pe_lamb_motor_ativo)) continue;'),
                ('    if (p->ano!=ano || dia<p->abertura-3',
                 '    if (p->origem==63063 && !pe_lamb_motor_ativo) continue;\n    if (p->ano!=ano || dia<p->abertura-3'),
            )),
        ):
            arquivo=fonte/nome
            texto=arquivo.read_text('utf8')
            for antes,depois in substituicoes:
                check(texto.count(antes)==1,'Ponto de ligação do motor divergente: '+antes)
                texto=texto.replace(antes,depois)
            arquivo.write_text(texto,'utf8')
        shutil.copy2(DIR/'copa_peru_lambayeque_motor.h',fonte)
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_provincial_direta(origem,fonte):
    from copa_peru_bagua_2026 import BAGUA
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for nome in ('copa_peru_locais_runtime.h','copa_peru_grupos_runtime.h'):
        shutil.copy2(DIR/nome,fonte)
    ordem=dict.fromkeys(t for rodada in BAGUA['rodadas'] for _,a,b,_,_ in rodada for t in (a,b))
    check(set(ordem)==set(BAGUA['campo']),'Grade de Bagua diverge da inscrição')
    (fonte/'copa_peru_bagua_posicoes.h').write_text('static const unsigned pe_bagua_posicoes[]={'+
        ','.join(str(BAGUA['campo'].index(t)) for t in ordem)+'};\n','utf8')
    p=fonte/'brasil_regional.h'
    s=p.read_text('utf8')
    a='    if (games != expected || played != games) continue;'
    check(s.count(a)==1,'Ponto de abertura da provincial direta divergente')
    s=s.replace(a,a+'\n    if (config->active==BRREG_DIRECT && !pe_local_direta(config,year)) continue;')
    a='const int peru_tabela=v && n>=8 && v[0]>=63033 && v[0]<63057'
    check(s.count(a)==1,'Registrador das tabelas peruanas divergente')
    s=s.replace(a,'const int peru_tabela=v && n>=8 && ((v[0]>=63033 && v[0]<63057) || v[0]==63059)')
    p.write_text('#define PE_PROVINCIAL_DIRETA\n#define PE_BAGUA_POSICOES\n'+s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_florida(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
    if (fonte/'selecoes_regionais_runtime.h').is_file() and 'sr_estado(best[k].reg)' not in (fonte/'fl26swiss.c').read_text('utf8'):
        from selecoes_regionais_integrar import separar_estado
        shutil.copy2(DIR/'selecoes_regionais_runtime.h',fonte)
        separar_estado(fonte)
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_amazonas(origem,fonte):
    from copa_peru_amazonas_2026 import AMAZONAS
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
    campo=AMAZONAS['campo']
    ordem=dict.fromkeys(t for rodada in AMAZONAS['rodadas'] for _,a,b,_,_ in rodada for t in (a,b))
    check(set(ordem)==set(campo),'Grade de Amazonas diverge da inscrição')
    (fonte/'copa_peru_amazonas_posicoes.h').write_text('static const unsigned pe_amazonas_posicoes[]={'+
        ','.join(str(campo.index(t)) for t in ordem)+'};\n','utf8')
    p=fonte/'brasil_regional.h'
    p.write_text('#define PE_AMAZONAS_POSICOES\n'+p.read_text('utf8'),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_huanuco_provincial(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe','*.pdb'))
    shutil.copy2(DIR/'copa_peru_locais_runtime.h',fonte)
    shutil.copy2(DIR/'copa_peru_arequipa_runtime.h',fonte)
    p=fonte/'brasil_regional.h';s=p.read_text('utf8')
    a='|| v[0]==63063) && v[1]==v[0]+1024u'
    b='(peru && config.active==BRREG_STATE && ties==6 && config.ngroups==5)'
    check(s.count(a)==s.count(b)==1,'Registrador da provincial de Huánuco divergente')
    s=s.replace(a,'|| v[0]==63063 || v[0]==63082) && v[1]==v[0]+1024u').replace(b,b+
        ' || (config.league==63082 && config.active==BRREG_STATE && ties==4 && config.ngroups==2)')
    p.write_text('#define PE_HUANUCO_PROVINCIAL\n'+s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


REFERENCIAS=[
    [2026,1,1,63130,63130,10,5,63132,0,0,80],
    [2026,1,1,63131,63131,15,6,63133,0,1,80],
    [2026,2,1,63132,63132,6,4,63015,0,0,120],
    [2026,3,3,63014,64040,1,6,65475,48,0,192],
    [2026,3,4,63015,64039,1,18,65475,36,0,170],
    [2026,3,1,63133,63133,6,4,65475,31,0,180],
]

def campos_referencia():
    ay=ayacucho()['clubes']
    tac=tuple(t for p in PROVINCIAS.values() for t in p)
    extras=[t for t in (*ay,*tac) if t not in IDS]
    ids={**IDS,**{t:79840+i for i,t in enumerate(extras)}}
    y=[ids[t] for t in ay];a=[ids[t] for t in tac]
    return [y[1:6],[79126,79131,*y[9:13]],[y[2],y[0],y[7],y[8]],a,y,y[9:13]]


def testar(fonte,tabelas=()):
    dll=WinDLL(str(fonte/'fl26brasil.dll'))
    fn=dll.fl26_swiss_peru_etapa
    fn.argtypes=[POINTER(c_uint32),c_int];fn.restype=c_int
    for v in REFERENCIAS:
        w=(c_uint32*len(v))(*v)
        check(fn(w,len(v)-1)==0 and fn(w,len(v))==len(v),'Leitor da Copa Perú divergente')
    comuns=[i for i,segundo in enumerate(potes()) if segundo and i not in (36,48)]
    check(len(comuns)==23,'Departamentos de referência incompletos')
    for rid,i in zip(range(63017,63040),comuns,strict=True):
        v=(c_uint32*11)(2028,3,1,rid,rid,6,4,65475,i,0,180)
        check(fn(v,len(v))==len(v),'O leitor recusou um departamento de referência')
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        t=Path(tmp);src=t/'fonte'
        preparar_fonte(fonte,src,{
            'copa_peru_runtime.h':{
                'static void cperu_listar(uint16_t r,const uint32_t* campo,unsigned n)':
                'lista(r,campo,n);return;'},
            **({'copa_peru_locais_runtime.h':{
                'static void pe_local_lista_direta(uint16_t r,const uint32_t* campo,unsigned n)':
                'lista(r,campo,n);return;'}}
                if 'PE_PROVINCIAL_DIRETA' in (fonte/'brasil_regional.h').read_text('utf8') else {}),
            'brasil_engine.h':{'static uint32_t br_registered_team(uint32_t id)':'return id<<14;'},
        })
        if (fonte/'copa_peru_lambayeque_runtime.h').is_file():
            p=src/'brasil_engine.h';s=p.read_text('utf8')
            a=s.index('static int br_make_kind_dates(');b=s.index('static int br_make_kind(',a)
            gerador=s[a:b]
            for antigo,novo in (
                ('(kc_create_fn)(uintptr_t)(g_base + CREATE_RVA)','lamb_criar'),
                ('((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))','lamb_agendar'),
                ('br_managed_field(reg, cl, n);',''),
            ):
                check(antigo in gerador,'Chamada do gerador de partidas divergente')
                gerador=gerador.replace(antigo,novo)
            p.write_text(s[:a]+gerador+s[b:],'utf8')
        if (fonte/'copa_peru_lambayeque_motor.h').is_file():
            p=src/'fl26swiss.c';s=p.read_text('utf8')
            a='static int pe_lamb_motor_ativo;'
            check(s.count(a)==1,'Estado do motor de Lambayeque divergente')
            p.write_text(s.replace(a,'static int pe_lamb_motor_ativo=1;'),'utf8')
        exe=t/'locais.exe'
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                        DIR/'test_copa_peru_locais.c','-o',exe,'-lkernel32'],check=True)
        campos=campos_referencia()
        v=[x for blocos in (REFERENCIAS,campos) for campo in blocos for x in campo]
        if (fonte/'copa_peru_tacna_runtime.h').is_file():
            ids=dict(zip((t for p in PROVINCIAS.values() for t in p),campos[3],strict=True))
            for j,d in enumerate(('2026-07-12','2026-07-18')):
                for s in CHAVES:
                    a,b,x,y=s[j]
                    v.extend((ids[a],ids[b],x,y,dia(d)))
            for d,a,b,x,y in (*QUADRANGULAR,('2026-08-09',LOC,SOC,0,1)):
                v.extend((ids[a],ids[b],x,y,dia(d)))
            cfg=configuracao_ayacucho(campos[4]);v.extend((len(cfg),*cfg))
            a=ayacucho()
            for h,f,x,y,z,w in a['primeira_fase']:
                v.extend((h,f,x,y,f,h,z,w))
            for chave in ('oitavas','quartas','semifinais'):
                for jogo in a[chave]:
                    v.extend((*jogo,0,0) if len(jogo)==6 else jogo)
            _,h,f,x,y,*_=a['final'];v.extend((h,f,x,y,0,0,0,0))
            comuns=[t for t in tabelas if 'sequencia' not in t]
            v.append(len(comuns))
            for tabela in comuns:
                cfg=tabela.get('config',())
                grade=tabela.get('grade_inicial',())
                if tabela['rota'][3]==63023 and (fonte/'copa_peru_amazonas_posicoes.h').is_file():
                    from copa_peru_amazonas_2026 import AMAZONAS
                    rodadas=AMAZONAS['rodadas']
                    grade=(63023,768|12,len(rodadas),sum(map(len,rodadas)),
                           *(x for i,r in enumerate(rodadas,1) for _,a,b,_,_ in r for x in (i,a,b)))
                v.extend((len(cfg),*cfg,*tabela['rota'],*tabela['campo'],*grade,
                          *tabela['placares'],*tabela.get('liga_final',())))
            if (fonte/'copa_peru_grupos_runtime.h').is_file():
                encadeadas=[t for t in tabelas if 'sequencia' in t]
                v.append(len(encadeadas))
                for tabela in encadeadas:
                    v.extend((*tabela['rota'],*tabela['vagas'],len(tabela['sequencia'])))
                    for etapa in tabela['sequencia']:
                        cfg,grade,passagem=etapa['config'],etapa['grade'],etapa.get('passagem',())
                        decisivos=etapa.get('decisivos',())
                        v.extend((len(cfg),len(grade),len(passagem),len(decisivos),*cfg,*grade,*etapa['datas'],
                                  *etapa['campo'],*etapa['placares'],*passagem,*decisivos))
        if (fonte/'copa_peru_lambayeque_runtime.h').is_file():
            apuracao=json.loads((DIR/'copa_peru_inventario_2026.json').read_bytes())['departamentos']['Lambayeque']['apuracao_referencia']
            for fase in apuracao['series']:
                for serie in fase:
                    v.extend((*serie['gols_ida'],*serie['gols_volta'],*(serie['penaltis_volta'] or (0,0)),
                              serie['clubes_ida'].index(serie['vence'])))
        r=subprocess.check_output([exe],input=' '.join(map(str,v)),
                                  encoding='utf8',cwd=t).strip()
    print(r)
    print('Potes nacionais: 23 rotas de referência e dois formatos departamentais próprios.')
    return r


def publicar(candidata,origem,fonte):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    s=candidata/'SiderAddons/modules';e=candidata/'FL26 Mod Studio/pack/modules'
    dll='fl26brasil.dll';lua='brasil_config.lua'
    antes={p:p.read_bytes() for p in (s/dll,e/dll,s/lua,e/lua)}
    check(antes[s/dll]==antes[e/dll]==(origem/dll).read_bytes() and antes[s/lua]==antes[e/lua],
          'Módulos de origem divergentes')
    lib=(fonte/dll).read_bytes();loader=leitor(antes[s/lua])
    r=candidata/'Conferencia/ordem2/copa-peru-carreira.json'
    check(not r.exists(),'Rotas já publicadas')
    rel={'fonte':str(fonte.relative_to(PROJECT)),'sha256_dll':sha256(lib).hexdigest(),
         'manifestos_lua':testar_leitor(loader),'replay':testar(fonte),'rotas_de_referencia':REFERENCIAS,
         'campos_de_referencia':campos_referencia(),
         'limites':'Inscrições locais de referência em bancada. Configurar os calendários e registros locais '
                   'homologados para habilitar as rotas na carreira. Tacna e Ayacucho usam decisões diferentes. '
                   'A nacional conserva os dois potes do campo-base para os departamentos sem rota habilitada.'}
    novos={**dict.fromkeys((s/dll,e/dll),lib),**dict.fromkeys((s/lua,e/lua),loader),
           r:(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()}
    return len(gravar(novos,{**antes,r:None}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('origem',type=Path);p.add_argument('fonte',type=Path)
    p.add_argument('--publicar',type=Path);p.add_argument('--testar',action='store_true')
    p.add_argument('--lote',type=Path)
    p.add_argument('--repescagem',action='store_true')
    p.add_argument('--liga-final',action='store_true')
    p.add_argument('--campos-grandes',action='store_true')
    p.add_argument('--quadrangular-repescagem',action='store_true')
    p.add_argument('--grupos-finais',action='store_true')
    p.add_argument('--repescagem-encadeada',action='store_true')
    p.add_argument('--vagas-locais',action='store_true')
    p.add_argument('--finais-distritais',action='store_true')
    p.add_argument('--segundos-grupos',action='store_true')
    p.add_argument('--reordenacao-grupos',action='store_true')
    p.add_argument('--desempate-grupos',action='store_true')
    p.add_argument('--grupos-sequenciais',action='store_true')
    p.add_argument('--grupos-com-chave',action='store_true')
    p.add_argument('--provincial-direta',action='store_true')
    p.add_argument('--lambayeque',action='store_true')
    p.add_argument('--florida',action='store_true')
    p.add_argument('--amazonas',action='store_true')
    p.add_argument('--huanuco-provincial',action='store_true')
    a=p.parse_args();origem=a.origem.resolve();fonte=a.fonte.resolve()
    if a.publicar:
        print(publicar(a.publicar.resolve(strict=True),origem,fonte))
    elif a.testar:
        testar(fonte,json.loads(a.lote.read_bytes())['etapas'] if a.lote else ())
    elif a.repescagem:
        compor_repescagem(origem,fonte)
    elif a.liga_final:
        compor_liga_final(origem,fonte)
    elif a.campos_grandes:
        compor_campos_grandes(origem,fonte)
    elif a.quadrangular_repescagem:
        compor_quadrangular_repescagem(origem,fonte)
    elif a.grupos_finais:
        compor_grupos_finais(origem,fonte)
    elif a.repescagem_encadeada:
        compor_repescagem_encadeada(origem,fonte)
    elif a.vagas_locais:
        compor_vagas_locais(origem,fonte)
    elif a.finais_distritais:
        compor_vagas_locais(origem,fonte,distritais=True)
    elif a.segundos_grupos:
        compor_segundos_grupos(origem,fonte)
    elif a.reordenacao_grupos:
        compor_reordenacao_grupos(origem,fonte)
    elif a.desempate_grupos:
        compor_desempate_grupos(origem,fonte)
    elif a.grupos_sequenciais:
        compor_grupos_sequenciais(origem,fonte)
    elif a.provincial_direta:
        compor_provincial_direta(origem,fonte)
    elif a.lambayeque:
        compor_lambayeque(origem,fonte)
    elif a.florida:
        compor_florida(origem,fonte)
    elif a.amazonas:
        compor_amazonas(origem,fonte)
    elif a.huanuco_provincial:
        compor_huanuco_provincial(origem,fonte)
    elif a.grupos_com_chave:
        compor_grupos_com_chave(origem,fonte)
    else:
        compor(origem,fonte)
