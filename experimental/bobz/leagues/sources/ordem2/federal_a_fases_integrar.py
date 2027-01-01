"""Compõe as zonas de agosto e o fechamento esportivo do Federal A."""
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import DIR, PROJECT, check, index, table_dir, validate
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar
from federal_a_fases import RESULTADOS, abertura, eliminatorias, series_por_chave
from pacena import empacotar

PRIMEIRA=(25600,27648,29696,31744)
GRUPOS=(26624,28672,30720,32768)
CAM,REV=64120,64121
FIM_RODADAS=(215,222,224,229,235,241,249,256,263)
FONTES={
    'regulamento':'https://assets1.afa.com.ar/2026/BOLETINES/14-REGLAMENTO-FEDERAL-A-2026-14.04.26.pdf',
    'quartas':'https://www.afa.com.ar/es/posts/torneo-federal-a-definidos-los-cruces-de-los-cuartos-de-final',
    'revalida4':'https://www.afa.com.ar/es/posts/federal-a-cronograma-para-la-cuarta-fase-de-la-revalida',
    'revalida5':'https://www.afa.com.ar/es/posts/federal-a-se-definen-los-finalistas-de-la-revalida',
    'descenso':'https://www.soloascenso.com.ar/notas/atletico-escobar/se-confirmaron-los-cuatro-descensos-en-el-federal-a/233094',
    'boca_unidos':'https://assets1.afa.com.ar/2026/D/OCT26/BOLETIN-NRO-88-26.pdf',
    'resultados':RESULTADOS['fonte'],
}


def grade():
    dados=[]
    for campo in abertura()['segunda_e_revalida']:
        jogos=[]
        for d,a,b,*_ in RESULTADOS['segunda_e_revalida']:
            if a in campo and b in campo:
                dia_=dia(d)
                rodada=next(i for i,f in enumerate(FIM_RODADAS,1) if dia_<=f)
                jogos.append((rodada,dia_,a,b))
        check(len(jogos)==len(campo)*(len(campo)-1)//2 and len({r for r,*_ in jogos})==9,
              'Turno de agosto do Federal A divergente')
        for r in range(1,10):
            torneio=[j[2:] for j in jogos if j[0]==r]
            check(len({z for v in torneio for z in v})==2*len(torneio)==2*(len(campo)//2),
                  f'Confrontos duplicados da rodada {r}')
        dados.append((campo,jogos))
    return dados


def cabecalho():
    def v(xs):return '{'+','.join(map(str,xs))+'}'
    dados=grade();a=abertura();refs=eliminatorias(a)
    titulo=RESULTADOS['fase_titulo'];revalida=RESULTADOS['revalida']
    partidas=[]
    for r,k,pares in ((CAM,50,series_por_chave(titulo[:8],a['quartas'])),
                      (CAM,51,series_por_chave(titulo[8:12],refs['semis_campeonato'])),(CAM,52,[(titulo[-1],)]),
                      *((REV,50+i,fase) for i,fase in enumerate(revalida[:3])),
                      (REV,53,[list(x)+[y] for x,y in zip(revalida[3],refs['voltas_semis_projetadas'],strict=True)]),
                      (REV,57,[(['2026-09-27',77930,77936,1,1],)])):
        for dupla in pares:
            dat,x,y,*_=dupla[0]
            partidas.append((r,k,x,y,dia(dat),dia(dupla[1][0]) if len(dupla)>1 else 0))
    return ('static const unsigned fa_campo_n[4]='+v(len(c) for c,_ in dados)+';\n'
            'static const unsigned fa_campo_id[4][10]='+v(v(c) for c,_ in dados)+';\n'
            'static const unsigned fa_mandos[4][45][3]='+
            v(v(v((r,c.index(a),c.index(b))) for r,_,a,b in j) for c,j in dados)+';\n'
            'static const uint32_t fa_ko_datas[][6]='+v(v(p) for p in partidas)+';\n')


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'federal_a_runtime.h',saida)
    (saida/'federal_a_2026.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "copas_janeiro_runtime.h"','#include "copas_janeiro_runtime.h"\n#include "federal_a_runtime.h"'),
        ('brasil_regional.h','  ur_copas_tick(year,day);','  ur_copas_tick(year,day);\n  fa_tick(year,day);'),
        ('brasil_grid.h','value==1369 ||','value==1369 || value==26624 || value==28672 || value==30720 || value==32768 ||'),
        ('fl26swiss.c','#define LPH_MAX 192','#define LPH_MAX 256'),
        ('brasil_engine.h','{64122,64122,64122,64122}}','{64122,64122,64122,64122},{64120,64120,64120},'
         '{64121,64121,64121,64121,64121,64121,64121}}'),
        ('brasil_engine.h','{51,52,53,54}}','{51,52,53,54},{50,51,52},{56,57,50,51,52,53,54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+13 && ur_copas_ativas()) return UR_LIGACUP;',
         '  if (cp==BR_LOCAL_CP+13 && ur_copas_ativas()) return UR_LIGACUP;\n'
         '  if (cp==BR_LOCAL_CP+14 && fa_ativa()) return FA_CAM;\n'
         '  if (cp==BR_LOCAL_CP+15 && fa_ativa()) return FA_REV;'),
        ('brasil_engine.h','  if (reg==UR_LIGACUP && ur_copas_ativas()) return BR_LOCAL_CP+13;',
         '  if (reg==UR_LIGACUP && ur_copas_ativas()) return BR_LOCAL_CP+13;\n'
         '  if (reg==FA_CAM && fa_ativa()) return BR_LOCAL_CP+14;\n'
         '  if (reg==FA_REV && fa_ativa()) return BR_LOCAL_CP+15;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+13)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+15)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4};','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7};'),
        ('fl26swiss.c','  if ((reg==UR_SUPER || reg==UR_LIGACUP) && ur_copas_ativas()) return 0;',
         '  if ((reg==UR_SUPER || reg==UR_LIGACUP) && ur_copas_ativas()) return 0;\n'
         '  if (fa_propria((uint16_t)reg) && reg!=fa_registrando) return 0;'),
        ('primera_auf_menu.h','static int ur1_menu_tabelas(void)',
         'static const brreg_t ur2_menu={.league=UR2_GROUP,.cup=UR2_PLAY,.ngroups=2,.group_sizes={7,7}};\n\n'
         'static int ur_auf_menu_tabelas(unsigned rid,unsigned n)'),
        ('primera_auf_menu.h','  unsigned char* reg=get_rec(UR1_GROUP);','  unsigned char* reg=get_rec(rid);'),
        ('primera_auf_menu.h','rec_count(reg)!=16','rec_count(reg)!=2*n'),
        ('primera_auf_menu.h','  const uint16_t rid=UR1_GROUP;','  const uint16_t fase=rid;'),
        ('primera_auf_menu.h','i<8','i<n'),
        ('primera_auf_menu.h','inscritos[8*g+i]','inscritos[n*g+i]'),
        ('primera_auf_menu.h','br_count(linhas,8,&rid,','br_count(linhas,n,&fase,'),
        ('primera_auf_menu.h','ano==2026 && today()>=160','rid==UR1_GROUP && ano==2026 && today()>=160'),
        ('primera_auf_menu.h','br_group_rows[g]+8','br_group_rows[g]+n'),
        ('fl26swiss.c','  if (cfg==&ur1_menu) return ur1_menu_tabelas();',
         '  if (cfg==&ur1_menu) return ur1_menu_tabelas();\n'
         '  if (cfg==&ur2_menu) return ur_auf_menu_tabelas(UR2_GROUP,7);'),
        ('fl26swiss.c','  if (comp==234 && ur1_ativa() && br_reg_matches(UR1_GROUP,orc_cal_year(),NULL)) return &ur1_menu;',
         '  if (comp==234 && ur1_ativa() && br_reg_matches(UR1_GROUP,orc_cal_year(),NULL)) return &ur1_menu;\n'
         '  if (comp==235 && ur2_ativa() && br_reg_matches(UR2_GROUP,orc_cal_year(),NULL)) return &ur2_menu;'),
    ):
        p=saida/nome;s=p.read_text('utf8');check(s.count(a)==(4 if a=='i<8' else 1),'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    p=saida/'primera_auf_menu.h'
    with p.open('a',encoding='utf8') as f:
        f.write('\nstatic int ur1_menu_tabelas(void){return ur_auf_menu_tabelas(UR1_GROUP,8);}\n')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l=='lphase 345 1369 1']
    ls[i]='lphase 345 1369 5'
    ca,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    fi,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for rid,(_,jogos) in zip(GRUPOS,grade(),strict=True):
        dias=[min(d for r,d,*_ in jogos if r==i) for i in range(1,10)]
        ls[ca]+=' '+' '.join(map(str,(rid,9,*dias)))
        for r,d,a,b in jogos:
            if d!=dias[r-1]:ls[fi]+=f' {rid} {a} {b} {dias[r-1]} {d}'
    for rid,n in zip(PRIMEIRA[1:],('Primera Fase - Zona 2','Primera Fase - Zona 3','Primera Fase - Zona 4'),strict=True):
        ls.extend((f'lphase {PRIMEIRA[0]} {rid} 5',f'lpname {rid} {n}'))
    for rid,n in zip(GRUPOS,('Segunda Fase - Zona A','Segunda Fase - Zona B','Reválida - Zona A','Reválida - Zona B'),strict=True):
        ls.extend((f'lphase {PRIMEIRA[0]} {rid} 5',f'lpname {rid} {n}'))
    ls.extend((f'lphase {PRIMEIRA[0]} {CAM} 2', f'lphase {PRIMEIRA[0]} {REV} 2',
               f'lpname {CAM} Fase Campeonato',f'lpname {REV} Eliminatorias de la Reválida'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    arq=db/'CompetitionRegulation.bin';regs=index(arq,'CompetitionRegulation')
    check(not (set(GRUPOS)|{CAM,REV})&regs.keys(),'Faixa de fases do Federal A ocupada')
    for i,(rid,(_,jogos)) in enumerate(zip(GRUPOS,grade(),strict=True)):
        row=bytearray(regs[PRIMEIRA[i]]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[11]=(row[11]&192)|(10 if len(jogos)==45 else 9)
        row[20:135]=f'Federal A - {"Segunda Fase" if i<2 else "Reválida"} {"AB"[i%2]}'.encode().ljust(115,b'\0')
        regs[rid]=bytes(row)
    for rid,n,nome in ((CAM,8,'Fase Campeonato'),(REV,24,'Reválida')):
        row=bytearray(regs[1091]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=821&255,821>>8;row[11]=(row[11]&192)|n
        row[20:135]=nome.encode().ljust(115,b'\0');regs[rid]=bytes(row)
    for p in db.glob('*.bin'):
        if p==arq:(dest/p.name).write_bytes(empacotar(p,[regs[i] for i in sorted(regs)]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def publicar(candidata,palco,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata portátil de desenvolvimento')
    sider=candidata/'SiderAddons';mundo=sider/'livecpk/_FL26Brasil'
    receitas=(sider/'modules/fl26world.txt',mundo/'fl26world.txt')
    raw=receitas[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    check(receitas[1].read_bytes()==raw and receita(raw)==novo,'Receita de publicação divergente')
    validate(mundo,palco)
    nome='fl26brasil.dll';dlls=(sider/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
    check(all(p.read_bytes()==(anterior/nome).read_bytes() for p in dlls),'Composição anterior divergente')
    rel={'rids':[ *PRIMEIRA,*GRUPOS,CAM,REV ],'historico':abertura(),'fases':eliminatorias(abertura()),'fontes':FONTES,
         'controles':conferir(fonte/nome,novo)}
    fases=[list(map(int,l.split()[1:])) for l in novo.decode().splitlines() if l.startswith('lphase ')]
    flat=[v for fase in fases for v in fase]
    lib=ctypes.CDLL(str((fonte/nome).resolve()))
    from _ctypes import FreeLibrary
    try:
        lib.fl26_swiss_lphase.argtypes=(ctypes.POINTER(ctypes.c_uint32),ctypes.c_int)
        check(lib.fl26_swiss_lphase((ctypes.c_uint32*len(flat))(*flat),len(flat))==len(fases),
              'A DLL recusou o vetor de fases do menu')
        rel['total_fases_no_menu']=len(fases)
        rel['fases_no_menu']=[l[1:] for l in fases if l[0]==PRIMEIRA[0]]
    finally:
        FreeLibrary(lib._handle)
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_federal_a_fases.py',fonte],
                         text=True,encoding='utf8',capture_output=True,check=True)
    rel['replay']=teste.stdout.splitlines()
    rel['limites']=['Quatro clubes permanecem nas vagas do Regional até o registro na virada.',
                    'As duas voltas da semifinal e os dois jogos finais da Reválida usam placares simulados.',
                    'O Boletim 88 decidiu a série Boca Unidos–Gimnasia. O teste usa os dois placares administrativos da referência.',
                    'O desempate para três ou mais clubes e as sedes neutras exigem implementação complementar.']
    dados=dict.fromkeys(receitas,novo);dados.update(dict.fromkeys(dlls,(fonte/nome).read_bytes()))
    tab='CompetitionRegulation.bin';dados[table_dir(mundo)/tab]=(table_dir(palco)/tab).read_bytes()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    p=candidata/'Conferencia/ordem2/federal-a-fases.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true')
    p.add_argument('--publicar',nargs=2,type=Path)
    a=p.parse_args()
    if a.publicar:
        print(publicar(a.anterior.resolve(strict=True),a.saida.resolve(strict=True),*a.publicar))
    else:
        montar(a.anterior,a.saida) if a.banco else compor(a.anterior,a.saida)
