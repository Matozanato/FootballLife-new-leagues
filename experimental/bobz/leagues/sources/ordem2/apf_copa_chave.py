"""Transforma a chave publicada pela APF em referências entre partidas."""
import argparse
from datetime import date
from pathlib import Path
import shutil
import subprocess

from abertura import check
from apf_copa_banco import NORMAL, RIDS, campos
from bezinha.montar import normalizar
from copa_paraguai import EDICAO, TRIANGULARES, apurar, vencedor
from pacena import ZIG


def jogos():
    grupos=campos()
    tabela=EDICAO['partidas']
    m=apurar()
    orig={tid:i for i,tid in enumerate(t for campo in grupos for t in campo)}
    def team(nome):
        return NORMAL[normalizar(nome)]
    def ordem(seq):
        return sorted(seq, key=lambda j:int(''.join(c for c in j[8] if c.isdigit())))
    def fases(subset, rid, kind, refer):
        datas=[(date.fromisoformat(j[4])-date(2026,1,1)).days for j in subset]
        campo=[refer[team(nome)] for j in subset for nome in j[:2]]
        check(len(campo)==len(set(campo))<=32, 'A fase repete uma referência')
        return rid,kind,datas,campo,subset

    f1=ordem([j for j in tabela['abertura'] if not any(set(j[:2])<=set(t) for t in TRIANGULARES)])
    origem=orig.copy()
    abertura=[fases(f1[:10],RIDS[0],48,orig),fases(f1[10:],RIDS[1],48,orig)]
    for i, j in enumerate(f1):
        origem[team(vencedor(j))]=74+i
    for g,n in enumerate(m['triangulares']):
        for i,nome in enumerate(n[:2]):
            origem[team(nome)]=94+2*g+i

    f2=ordem(tabela['segunda'])
    segunda=[fases(f2[:10],RIDS[0],49,origem),fases(f2[10:],RIDS[1],49,origem)]
    for i,j in enumerate(f2):
        origem[team(vencedor(j))]=98+i
    avos=ordem(tabela['16_avos'])
    etapas=[fases(avos,541,50,origem)]
    for anterior,base,proxima,kind in ((avos,118,'oitavas',51),
            (ordem(tabela['oitavas']),134,'quartas',52),
            (ordem(tabela['quartas']),142,'semis',53)):
        origem={team(vencedor(j)):base+i for i,j in enumerate(anterior)}
        etapas.append(fases(ordem(tabela[proxima]),541,kind,origem))
    semis=ordem(tabela['semis'])
    for i,j in enumerate(semis):
        ganhador=vencedor(j)
        origem[team(ganhador)]=146+i
        origem[team(j[1] if j[0]==ganhador else j[0])]=148+i
    etapas.extend((fases(tabela['terceiro'],541,49,origem),fases(tabela['final'],541,54,origem)))
    tris=[]
    for rid,n in zip(RIDS[2:4],TRIANGULARES,strict=True):
        seq=sorted((j for j in tabela['abertura'] if set(j[:2])<=set(n)),key=lambda j:j[4])
        check(len(seq)==3,'Triangular incompleto')
        tris.append((rid,0,[(date.fromisoformat(j[4])-date(2026,1,1)).days for j in seq],
                     [orig[team(nome)] for j in seq for nome in j[:2]],seq))
    check(sum(len(e[2]) for e in (*abertura,*segunda,*etapas,*tris))==m['jogos'], 'Faltam jogos na chave')
    return abertura+segunda+etapas,tris


def numeros(seq):
    return ','.join(map(str,seq))


def cabecalho():
    etapas,tris=jogos()
    linhas=['typedef struct {uint16_t rid,primeira,limite; uint8_t kind,duelos,ganhador,pares[32]; uint16_t datas[16][2];} apf_copa_etapa_t;',
            'typedef struct {uint16_t rid,primeira; uint8_t pares[6];} apf_copa_tri_t;',
            'static const uint32_t apf_copa_ids[74]={'+numeros(t for g in campos() for t in g)+'};',
            'static const apf_copa_etapa_t apf_copa_etapas[]={']
    ordens=(74,84,98,108,118,134,142,146,0,0)
    for (rid,kind,d,pares,_),ordem in zip(etapas,ordens,strict=True):
        dias=','.join('{'+str(x)+',0}' for x in d)
        linhas.append('  {'+numeros((rid,min(d),max(d)+4,kind,len(d),ordem))+', {'+numeros(pares)+'}, {'+dias+'}},')
    linhas.extend(('};','static const apf_copa_tri_t apf_copa_tris[]={'))
    for i,(rid,_,d,pares,_) in enumerate(tris):
        linhas.append('  {'+numeros((rid,min(d)))+', {'+numeros(p-40-3*i for p in pares)+'}},')
    return '\n'.join((*linhas,'};',''))


def compor(anterior,fonte):
    shutil.copytree(anterior,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(Path(__file__).with_name('apf_copa_runtime.h'),fonte/'apf_copa_runtime.h')
    (fonte/'apf_copa_edicao.h').write_text(cabecalho(),'utf8')
    mudancas={
        'brasil_grid.h': [('(value >= 1 && value <= 1022)', '(value >= 1 && value <= 1022) || value==4637 || value==5661')],
        'brasil_regional.h': [
            ('static int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
             '                          int year, int today_idx, int first, int second, int latest, const char* label)',
             'static int brreg_schedule_dates(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
             '                          int year, int today_idx, int first, int second, int latest, const char* label,\n'
             '                          const uint16_t requested[][2])'),
            ('    if (d >= 365 || (abs(d-first) > scan_radius && (!second || abs(d-second) > scan_radius))) continue;',
             '    if (d >= 365 || (!requested && abs(d-first) > scan_radius && (!second || abs(d-second) > scan_radius))) continue;'),
            ('    for (unsigned t = 0; t < ties; t++)\n      if (same_club(field[2*t], h)',
             '    for (unsigned t = 0; t < ties; t++)\n'
             '      if ((!requested || abs(d-requested[t][0]) <= scan_radius ||\n'
             '           (second && abs(d-requested[t][1]) <= scan_radius)) &&\n'
             '          (same_club(field[2*t], h)'),
            ('same_club(field[2*t+1], a)) busy[t][d] = 1;', 'same_club(field[2*t+1], a))) busy[t][d] = 1;'),
            ('    first=inicio+(reg==6488 && kind==0x33 && t==1);\n'
             '    second=volta+(reg==6488 && kind==0x34 && t==1 ? 2 : 0);',
             '    first=requested ? requested[t][0] : inicio+(reg==6488 && kind==0x33 && t==1);\n'
             '    second=requested ? requested[t][1] : volta+(reg==6488 && kind==0x34 && t==1 ? 2 : 0);'),
            ('#include "ofi_a.h"',
             'static int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
             '                          int year, int today_idx, int first, int second, int latest, const char* label)\n'
             '{\n  return brreg_schedule_dates(reg,kind,field,ties,year,today_idx,first,second,latest,label,NULL);\n}\n\n'
             '#include "apf_copa_runtime.h"\n#include "ofi_a.h"'),
            ('  simon_tick(year,day);', '  simon_tick(year,day);\n  apf_copa_tick(year,day);'),
        ],
        'fl26swiss.c': [
            ('static uint32_t winner_now(uint16_t reg)\n{',
             'static uint32_t apf_copa_vencedor(int ano);\nstatic int apf_copa_banco_ativo(void);\n\n'
             'static uint32_t winner_now(uint16_t reg)\n{\n'
             '  if (reg==541 && apf_copa_banco_ativo()) return apf_copa_vencedor(orc_cal_year());'),
            ('static uint32_t ccup_ko_winner(uint16_t reg)\n{',
             'static uint32_t ccup_ko_winner(uint16_t reg)\n{\n'
             '  if (reg==541 && apf_copa_banco_ativo()) return winner_now(reg);'),
            ('static char brazil_layer_gen(void* ctx, uint64_t reg, uint64_t flag)\n{',
             'static char brazil_layer_gen(void* ctx, uint64_t reg, uint64_t flag)\n{\n'
             '  if (apf_copa_proprio((uint16_t)reg) && reg!=apf_tri_registrando) return 0;'),
        ],
    }
    for nome,trocas in mudancas.items():
        p=fonte/nome
        s=p.read_text('utf8')
        for a,b in trocas:
            check(s.count(a)==1,'Ponto de composição da Copa Paraguay divergente em '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('fonte',type=Path)
    a=p.parse_args()
    compor(a.anterior.resolve(strict=True),a.fonte.resolve())
