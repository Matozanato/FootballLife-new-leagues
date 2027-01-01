"""Campos e mandos da Simón Bolívar com um CID e três regulamentos de abertura."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from pacena import ZIG,empacotar
from expandir import PROJECT,check,cid,index,table_dir,u32,validate

DIR=Path(__file__).resolve().parent
EDICAO=json.loads((DIR/'simon_bolivar_2026.json').read_bytes())
CID=544
ABERTURA=(429,1453,2477)
QUADRANGULARES=tuple(429+1024*i for i in range(3,12))
NACIONAL=429+1024*12
ELIMINATORIA=429+1024*13
CHAVES=json.loads((DIR/'simon_eliminatorias_2026.json').read_bytes())


def dia(iso):
    return (date.fromisoformat(iso)-date(2026,1,1)).days


def grade(rid,grupos,jogos):
    clubes={r[0] for g in grupos for r in g}
    vinculos={r[0]:i for i,g in enumerate(grupos) for r in g}
    if len(clubes)!=sum(map(len,grupos)) or len(clubes)>32:
        raise ValueError(f'RID {rid}: grupos duplicados ou campo grande demais')
    encontros={(a,b) for _,_,a,b,*_ in jogos}
    esperados={(a[0],b[0]) for g in grupos for a in g for b in g if a!=b}
    if (len(encontros)!=len(jogos) or encontros!=esperados or
        any(vinculos[a]!=vinculos[b] for a,b in encontros)):
        raise ValueError(f'RID {rid}: mandos incompletos')
    cal,desvios=[],[]
    regs=[rid,len(clubes)|0x300|(0x400 if len(clubes)%2 else 0),6,len(jogos)]
    for rodada in range(1,7):
        partidas=sorted((dados for dados in jogos if dados[0]==rodada),key=lambda j:j[1:4])
        campo=[e for j in partidas for e in j[2:4]]
        if len(campo)!=len(set(campo)):
            raise ValueError(f'RID {rid}: clube duplicado na rodada {rodada}')
        nominal=min(dia(j[1]) for j in partidas)
        cal.append(nominal)
        for _,d,a,b,*_ in partidas:
            regs.extend((rodada,a,b))
            if dia(d)!=nominal:
                desvios.extend((rid,a,b,nominal,dia(d)))
    return regs,[rid,6,*cal],desvios


def configurar():
    departamentos=EDICAO['regionales']
    abertura=[]
    for idx,rid in enumerate(ABERTURA):
        regioes=departamentos[3*idx:3*idx+3]
        grupos=[g for d in regioes for g in d['grupos']]
        jogos=[j for d in regioes for j in d['juegos_iniciales']]
        cfg,cal,desvios=grade(rid,grupos,jogos)
        ids=list(dict.fromkeys(t for _,_,m,v,*_ in sorted(jogos,key=lambda j:j[:4]) for t in (m,v)))
        zonas=[(f"{d['departamento']} {letra}",[ids.index(r[0]) for r in g])
               for d in regioes for letra,g in zip(('A','B'),d['grupos'],strict=True)]
        abertura.append((ids,cfg,cal,desvios,zonas))
    grupos_finais=[grade(rid,[d['cuadrangular']],d['juegos_cuadrangular'])
                   for rid,d in zip(QUADRANGULARES,departamentos,strict=True)]
    nacional=grade(NACIONAL,EDICAO['nacional']['grupos'],EDICAO['nacional']['juegos'])
    if [len(bloco[0]) for bloco in abertura]!=[23,23,23] or len({t for b in abertura for t in b[0]})!=69:
        raise ValueError('Campo de abertura da edição divergente')
    return abertura,grupos_finais,nacional


def diretivas(raw):
    texto=raw.decode('utf8').splitlines()
    p,=[i for i,l in enumerate(texto) if l.startswith('league 429 ')]
    tubos=[l for l in texto if l.startswith('rcal 429 ')]
    check(len(tubos)==1,'Receita de calendário anterior da Simón diverge')
    texto.remove(tubos[0])
    liga,=[i for i,l in enumerate(texto) if l.startswith('league 223 ')]
    check(' demote=2 ' in texto[liga],'A liga profissional tem outro modelo de descenso')
    texto[liga]=texto[liga].replace(' demote=2 ',' demote=0 ')
    texto.remove('poff 733 up=223 low=429 entry=223:15,429:2')
    abertura,quadrangulares,nacional=configurar()
    linhas,datas,desvios=[],[],[]
    def nums(seq):
        return ' '.join(map(str,seq))
    def grade_linhas(cfg,cal,ajustes):
        linhas.append('xline fl26_swiss_brgrid '+nums(cfg))
        datas.extend(cal)
        desvios.extend(ajustes)
    for k,(rid,b) in enumerate(zip(ABERTURA,abertura,strict=True)):
        ids,cfg,cal,ajustes,zonas=b
        linha=f'league {rid} cid=544 region=93 country=145 conf=4 slot=291 tier=2 above=223 promote=0 demote=0 clubs=23 legs=2 cal=1 kickoff={cal[2]} name=Copa Simón Bolívar'
        if k==0:
            texto[p]=linha
        else:
            linhas.append(linha)
        grade_linhas(cfg,cal,ajustes)
        linhas.append('fieldblock '+nums((CID,2026,rid,1+23*k,23,69)))
        grupos=[v for _,z in zonas for v in (len(z),*(ids[s] for s in z))]
        linhas.append('xline fl26_swiss_brregional '+nums((rid,rid,2026,6,cal[2],cfg[3],6,0,*grupos)))
    for k,(reg,nome,campos) in enumerate(zip(QUADRANGULARES,(d['departamento'] for d in EDICAO['regionales']),quadrangulares,strict=True)):
        cfg,cal,ajustes=campos
        grade_linhas(cfg,cal,ajustes)
        g=2*(k%3)
        seeds=(256*g+1,256*(g+1)+2,256*(g+1)+1,256*g+2)
        linhas+=['xline fl26_swiss_brstate_pool '+nums((ABERTURA[k//3],reg,cal[2],6,2026,*seeds)),
                 f'lphase 429 {reg} 5',f'lpname {reg} {nome} · Cuadrangular']
    cfg,cal,ajustes=nacional
    grade_linhas(cfg,cal,ajustes)
    grupos=[v for g in EDICAO['nacional']['grupos'] for v in (4,*(r[0] for r in g))]
    chave=[NACIONAL,ELIMINATORIA,2026,2,cal[2],72,6,4,*grupos]
    for etapa,(ida,volta,t) in enumerate((('2026-10-10','2026-10-17',8),('2026-10-24','2026-11-01',4),
                                         ('2026-11-08','2026-11-15',2),('2026-11-29','2026-12-05',1))):
        chave.extend((dia(ida),dia(volta),t))
        if etapa==0:
            chave.extend(v for g in range(4) for v in (g*256+1,g*256+2,g*256+3,g*256+4))
        else:
            chave.extend(0x8000+k for k in range(1,2*t+1))
    linhas+=['xline fl26_swiss_brregional '+nums(chave),f'lphase 429 {ELIMINATORIA} 2',
             f'lpname {ELIMINATORIA} Fase nacional eliminatoria',
             'xline fl26_swiss_brregional '+nums((223,733,2026,4,dia('2026-12-16'),0,1,1,2,75088,75092,
                                                  dia('2026-12-16'),dia('2026-12-20'),1,1,2)),
             'lphase 223 733 2','lpname 733 Ascenso indirecto']
    for prefix,extra in (('xline fl26_swiss_br_dates ',datas),('xline fl26_swiss_br_fixture_days ',desvios)):
        pos,=[i for i,l in enumerate(texto) if l.startswith(prefix)]
        texto[pos]+=' '+nums(extra)
    texto.extend(linhas)
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(texto)+nl).encode()


def bancada(candidata,saida):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    p_reg,p_entry=(db/(n+'.bin') for n in ('CompetitionRegulation','CompetitionEntry'))
    regs=index(p_reg,'CompetitionRegulation')
    entradas=index(p_entry,'CompetitionEntry')
    clubes=index(db/'Team.bin','Team')
    check(not set((*ABERTURA[1:],*QUADRANGULARES,NACIONAL,ELIMINATORIA))&regs.keys(),
          'A família de RIDs da Simón Bolívar tem colisões')
    check(regs[ABERTURA[0]][9]==4 and cid(regs[ABERTURA[0]],8,2320)==CID,'RID original incompatível')
    campo=sorted((r for r in entradas.values() if cid(r,8,11)==CID),key=lambda r:r[9])
    check(len(campo)==16,'Campo original incompatível')
    abertura,quadrangulares,nacional=configurar()
    ordem=[t for b in abertura for t in b[0]]
    check(set(ordem)=={int(t) for t in EDICAO['clubes']}<=clubes.keys(),'Faltam os cadastros da edição')
    eids=[u32(r,4) for r in campo]
    eid=max(entradas)
    cortes=[]
    for pos,tid in enumerate(ordem,1):
        if pos<=len(eids):
            chave=eids[pos-1]
        else:
            eid+=1
            chave=eid
        r=bytearray(campo[0]); r[9]=pos
        struct.pack_into('<II',r,0,tid,chave)
        entradas[chave]=bytes(r)
    modelo=regs[429]
    for rod,n in zip((*ABERTURA,*QUADRANGULARES,NACIONAL),[23]*3+[4]*9+[24],strict=True):
        r=bytearray(modelo)
        r[:8]=struct.pack('<4H',0,rod,0,0)
        r[11]=(r[11]&192)|n
        regs[rod]=bytes(r)
    r=bytearray(regs[1359]);r[8],r[2320]=CID&255,CID>>8
    r[:8]=struct.pack('<4H',0,ELIMINATORIA,0,0)
    r[11]=(r[11]&192)|16
    regs[ELIMINATORIA]=bytes(r)
    alvo=table_dir(saida)
    alvo.mkdir(parents=True)
    for p,tabela in ((p_reg,regs),(p_entry,entradas)):
        (alvo/p.name).write_bytes(empacotar(p,[tabela[k] for k in sorted(tabela)]))
    entradas=index(alvo/p_entry.name,'CompetitionEntry')
    regs=index(alvo/p_reg.name,'CompetitionRegulation')
    confirmados=sorted((r[9],u32(r,0)) for r in entradas.values() if cid(r,8,11)==CID)
    check(confirmados==list(enumerate(ordem,1)),'O banco releu outro campo')
    check({rid for rid,r in regs.items() if cid(r,8,2320)==CID}=={*ABERTURA,*QUADRANGULARES,NACIONAL,ELIMINATORIA},
          'O banco releu outra família de regulamentos')
    for i,rid in enumerate(ABERTURA):
        cortes.append([CID,2026,rid,1+23*i,23,69])
    return cortes,abertura,quadrangulares,nacional


def compor(anterior,fonte):
    shutil.copytree(anterior,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    abertura,_,nacional=configurar()
    linhas=['static const trfa_zone_t simon_zones[18]={']
    for rid,bloco in zip(ABERTURA,abertura,strict=True):
        for rotulo,slots in bloco[-1]:
            linhas.append(f'  {{{rid},0,{len(slots)},{{{",".join(map(str,slots))}}},{json.dumps(rotulo,ensure_ascii=False)}}},')
    linhas.extend(('};','static const trfa_zone_t simon_national[6]={'))
    grade_nacional=nacional[0]
    ids=list(dict.fromkeys(t for i,t in enumerate(grade_nacional[4:]) if i%3))
    for i,g in enumerate(EDICAO['nacional']['grupos']):
        slots=','.join(str(ids.index(r[0])) for r in g)
        linhas.append(f'  {{{NACIONAL},0,4,{{{slots}}},"Grupo {chr(65+i)}"}},')
    linhas+=['};','static const uint32_t simon_chaves[4][16]={']
    for fase in CHAVES['partidas']:
        valores=','.join(str(t) for j in fase for t in j[:2])
        linhas.append('  {'+valores+'},')
    (fonte/'simon_edicao.h').write_text('\n'.join(linhas+['};','']),'utf8')
    shutil.copy2(DIR/'simon_tabelas.h',fonte/'simon_tabelas.h')
    substituicoes={
        'brasil_grid.h':{'|| fl27_new_league(value)':'|| fl27_new_league(value) || (value>=1453 && value<=12717 && (value&1023)==429)'},
        'brasil_regional.h':{
            'static int pe2_pool(uint16_t);':'static int pe2_pool(uint16_t);\nstatic int simon_q(unsigned);\n'
                'static void simon_tick(int,int);\n'
                'static int simon_pares(unsigned,const br_row_t[BRREG_GROUPS][BRREG_GROUP_SIZE],const uint32_t*,uint32_t*);\n'
                'static int simon_indireto(int,uint32_t*);',
            '  if (!v || n < 8 ||\n      !((v[0]==CH_B':
                '  int sb=v && n>=8 && v[6]==6 && ((v[0]==12717 && v[1]==13741 && v[3]==BRREG_STATE && v[5]==72 && v[7]==4) ||\n'
                '         ((v[0]==429 || v[0]==1453 || v[0]==2477) && v[0]==v[1] && v[3]==BRREG_TABLE && v[5]==66 && !v[7]));\n'
                '  if (!v || n < 8 ||\n      !(sb || (v[0]==CH_B',
            '(v[6]>4 && !(v[0]==50176':'(v[6]>4 && !sb && !(v[0]==50176',
            '  if (!v || (!auf && !pe && n!=9 && n!=11)':'  int sb=v && n==9 && (v[0]==429 || v[0]==1453 || v[0]==2477) && simon_q(v[1]) && v[3]==6;\n'
                '  if (!v || (!auf && !pe && !sb && n!=9 && n!=11)',
            '(!auf && v[0]>1022)':'(!auf && !sb && v[0]>1022)',
            '(!auf && !pe && v[1] > 1022':'(!auf && !pe && !sb && v[1] > 1022',
            '    } else if (!ec) br_sort(groups[g], count);':
                '    } else if (config->league==429 || config->league==1453 || config->league==2477 || config->league==12717) {\n'
                '      if (!pe2_ordem(groups[g],count,&config->league,1,year) && groups[g][0].played==2*(int)(count-1)) return 0;\n'
                '    } else if (!ec) br_sort(groups[g], count);',
            '&& !pe2_pool(pool->reg)':'&& !pe2_pool(pool->reg) && !simon_q(pool->reg)',
            '  trfa_tick(year,day);':'  trfa_tick(year,day);\n  simon_tick(year,day);',
            '      if (!brreg_tables(config, year, ranks, overall)) break;':
                '      if (config->cup!=733 && !brreg_tables(config, year, ranks, overall)) break;',
            '      if (config->cup==PE2_CHAVE) valid=pe2_chaves(config,r,ranks,previous,eliminated,pairings);':
                '      if (config->cup==733) valid=simon_indireto(year,pairings);\n'
                '      else if (config->cup==13741) valid=simon_pares(r,ranks,previous,pairings);\n'
                '      else if (config->cup==PE2_CHAVE) valid=pe2_chaves(config,r,ranks,previous,eliminated,pairings);',
        },
        'trfa_tabelas.h':{
            'static int trfa_tables(void)\n{\n  trfa_table_t tabelas[70]={0};':
                'static int trfa_read(trfa_table_t* tabelas,const trfa_zone_t* zonas,unsigned n,int ano)\n{',
            'for (unsigned z=0;z<70;z++) {\n    const trfa_zone_t* group=trfa_zones+z;':
                'for (unsigned z=0;z<n;z++) {\n    const trfa_zone_t* group=zonas+z;',
            '  int ano=orc_cal_year();\n':'',
            '!=trfa_zones[z].reg':'!=zonas[z].reg',
            '  for (unsigned z=0;z<70;z++) {\n    unsigned n=trfa_zones[z].count;':
                '  return 1;\n}\n\nstatic int trfa_tables(void)\n{\n'
                '  trfa_table_t tabelas[70]={0};\n  if (!trfa_read(tabelas,trfa_zones,70,orc_cal_year())) return 0;\n'
                '  for (unsigned z=0;z<70;z++) {\n    unsigned n=trfa_zones[z].count;',
        },
        'fl26swiss.c':{
            '#include "trfa_chaves.h"':'#include "trfa_chaves.h"\n#include "simon_tabelas.h"',
            '  if (trfa_field(comp)) return &trfa_menu;': '  if (trfa_field(comp)) return &trfa_menu;\n'
                '  if (simon_field(comp,simon_national,6) && br_reg_matches(12717,orc_cal_year(),NULL)) return &simon_final_menu;\n'
                '  if (simon_field(comp,simon_zones,18)) return &simon_menu;',
            '  if (cfg==&trfa_menu) return trfa_tables();':'  if (cfg==&trfa_menu) return trfa_tables();\n'
                '  if (cfg==&simon_menu) return simon_tables(simon_zones,18);\n'
                '  if (cfg==&simon_final_menu) return simon_tables(simon_national,6);',
            '    if (br_group_config==&trfa_menu) nm=trfa_zones[pg_grp[g]].name;':
                '    if (br_group_config==&trfa_menu) nm=trfa_zones[pg_grp[g]].name;\n'
                '    else if (br_group_config==&simon_menu) nm=simon_zones[pg_grp[g]].name;\n'
                '    else if (br_group_config==&simon_final_menu) nm=simon_national[pg_grp[g]].name;',
            'if (br_state_pool_for((uint16_t)reg) && (uint16_t)reg != br_state_pool_registering)':
                'if ((br_state_pool_for((uint16_t)reg) || reg==SIMON_NACIONAL) && (uint16_t)reg != br_state_pool_registering)',
        },
    }
    for nome,trechos in substituicoes.items():
        p=fonte/nome
        s=p.read_text('utf8')
        for a,b in trechos.items():
            check(s.count(a)==1,'Fonte da Simón Bolívar diverge em '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def compor_join(anterior,fonte):
    shutil.copytree(anterior,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'simon_movimentos.h',fonte/'simon_movimentos.h')
    path=fonte/'fl26join.c'
    s=path.read_text('utf8')
    for a,b in (
        ('static int cal_exchanged(uint16_t id)\n{',
         'static int simon_moved;\nstatic int cal_exchanged(uint16_t id)\n{\n'
         '  if (simon_moved && (id==223 || id==429 || id==1453 || id==2477)) return 1;'),
        ('static void cal_exchange(const uint16_t* closed, int nclosed)\n{',
         '#include "simon_movimentos.h"\n\nstatic void cal_exchange(const uint16_t* closed, int nclosed)\n{'),
        ('  for (int i = 0; i < g_ncpair; i++) {\n    cpair_t* p = &g_cpair[i];',
         '  if (!simon_moved && simon_apply(closed,nclosed,blk,mask,club)) simon_moved=1;\n'
         '  for (int i = 0; i < g_ncpair; i++) {\n    cpair_t* p = &g_cpair[i];'),
        ('    g_calendar_closing_year = -1;', '    g_calendar_closing_year = -1;\n    simon_moved=0;'),
        ('      g_calendar_closing_year = closing_year;', '      g_calendar_closing_year = closing_year;\n      simon_moved=0;'),
    ):
        check(s.count(a)==1,'Ponto de integração anual divergente em '+a)
        s=s.replace(a,b)
    path.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26join.dll',
                    'fl26join.c','-lkernel32'],cwd=fonte,check=True)


def publicar(candidata,brasil,join):
    from equador import conferir
    from test_campos_seriados import testar as testar_inscricao
    sys.path.insert(0,str(DIR.parent/'brasil'))
    from adesao_paulista import gravar
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    paths=(mod/'fl26world.txt',mundo/'fl26world.txt')
    raw=paths[0].read_bytes()
    check(raw==paths[1].read_bytes(),'As duas receitas divergem')
    nova=diretivas(raw)
    provas=conferir(brasil/'fl26brasil.dll',nova)
    dados=dict.fromkeys(paths,nova)
    hashes={}
    for modulo,fonte in (('brasil',brasil),('join',join)):
        nome='fl26'+modulo+'.dll'
        anterior=PROJECT/'.work/ordem2-raiz/peru-liga2'/(modulo+'-virada-01')/nome
        for p in (mod/nome,editor/nome):
            check(p.read_bytes()==anterior.read_bytes(),'A DLL de origem diverge em '+nome)
        dados.update(dict.fromkeys((mod/nome,editor/nome),(fonte/nome).read_bytes()))
        hashes[nome]=sha256(dados[mod/nome]).hexdigest()
    with TemporaryDirectory(dir=brasil.parent) as tmp:
        palco=Path(tmp)/'mundo'
        cortes,abertura,*_=bancada(candidata,palco)
        total=sum(v[4] for v in cortes)
        check(total==69,'Número de inscritos mudou')
        vetores=testar_inscricao(join,palco,cortes,mod/'brasil_config.lua')
        check([v[6:] for v in vetores]==[b[0] for b in abertura],'A carreira releu outros inscritos')
        db=table_dir(mundo)
        for p in db.glob('*.bin'):
            n=table_dir(palco)/p.name
            if n.is_file():
                dados[p]=n.read_bytes()
            else:
                shutil.copy2(p,n)
        (palco/'fl26world.txt').write_bytes(nova)
        validate(palco)
    rel={'cid':CID,'clubes':69,'inscricao':cortes,'zonas':18,'partidas_de_grupos':378,'eliminatorias':30,
         'fontes':{'grupos':EDICAO['fuentes'],'eliminatorias':CHAVES['fontes']},'controles':provas,'sha256':hashes,
         'divergencia':'A tabela do Beni soma dois gols adicionais para Primero de Mayo frente aos placares consultados.',
         'projecao':'Após a troca anual, os novos clubes ocupam as posições de quem ascendeu. A FBF publica o novo desenho por associação.',
         'pendencias':'Fair play e limites etários e de estrangeiros em campo.'}
    p=candidata/'Conferencia/ordem2/simon-carreira.json'
    dados[p]=(json.dumps(rel,indent=2,ensure_ascii=False)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bancada',nargs=2,type=Path,metavar=('CANDIDATA','SAIDA'))
    parser.add_argument('--compor',nargs=2,type=Path,metavar=('ANTERIOR','FONTE'))
    parser.add_argument('--compor-join',nargs=2,type=Path,metavar=('ANTERIOR','FONTE'))
    parser.add_argument('--publicar',nargs=3,type=Path,metavar=('CANDIDATA','BRASIL','JOIN'))
    args=parser.parse_args()
    preliminar,quadrangulares,nacional=configurar()
    if args.bancada:
        c,saida=args.bancada
        cortes,*_=bancada(c.resolve(strict=True),saida.resolve())
        (saida/'cortes.json').write_text(json.dumps(cortes,indent=2)+'\n','utf8')
    if args.compor:
        compor(*(p.resolve() for p in args.compor))
    if args.compor_join:
        compor_join(*(p.resolve() for p in args.compor_join))
    if args.publicar:
        print(publicar(*(p.resolve(strict=True) for p in args.publicar)))
    print({'clubes':sum(len(b[0]) for b in preliminar), 'zonas':sum(len(b[-1]) for b in preliminar),
           'partidas':sum(b[1][3] for b in preliminar)+sum(b[0][3] for b in quadrangulares)+nacional[0][3]})
