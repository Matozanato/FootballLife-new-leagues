"""Monta a Primera C em uma entrada de 28 clubes, com 84 jogos interzonais."""
import argparse
import ctypes
from _ctypes import FreeLibrary
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT,check,cid,index,table_dir,u32
from primera_c_clubes import DIR, EDICAO, IDS
from brasil.adesao_paulista import gravar
from capacidade.piloto_grade_bezinha import adicionar_liga_pareada
from expandir import KEYS,REC,validate
from editor_modules import EditorModules

REGULAR,ELIMINATORIA,CID=56320,57344,830


def configurar(projetar):
    ids=dict(IDS)
    if projetar:
        ids[290]=73368
        ids[346]=ids[1075]
    grupos=[[ids[t] for t,c in sorted(((int(k),v) for k,v in EDICAO['clubes'].items()),key=lambda v:v[0])
             if c['zona']==z] for z in ('Zona A','Zona B')]
    check(len(set(grupos[0]+grupos[1]))==28,'Clube duplicado na inscrição projetada')
    dia=lambda iso:(date.fromisoformat(iso)-date(2026,1,1)).days
    rodadas=[]
    datas=[REGULAR,32]
    grade=[REGULAR,28|0x300,32,448]
    for n in range(1,33):
        jogos=[(dia(d),ids[a],ids[b]) for r,d,a,b,*_ in EDICAO['partidas'] if r==n]
        check(len(jogos)==14 and len({t for _,a,b in jogos for t in (a,b)})==28,'Rodada incompleta')
        datas.append(min(d for d,_,_ in jogos))
        for d,a,b in jogos:
            grade.extend((n,a,b))
            rodadas.append((n,d,a,b))
    chaves=[REGULAR,ELIMINATORIA,2026,2,datas[2],448,2,4]
    for g in grupos:
        chaves.extend((14,*g))
    # O compositor usa as referências específicas do regulamento a cada fase.
    for inicio,volta,n,refs in [
        ('2026-10-17','2026-10-24',7,[(256+7,2),(7,256+2),(256+6,3),(6,256+3),(256+5,4),(5,256+4),(1,257)]),
        ('2026-10-31','2026-11-08',3,[(0x8001,0x8006),(0x8002,0x8005),(0x8003,0x8004)]),
        ('2026-11-15','2026-11-29',2,[(0x8001,0x8003),(0x8002,1)]),
        ('2026-12-05','2026-12-12',1,[(0x8001,0x8002)]),
    ]:
        chaves.extend((dia(inicio),dia(volta),n|0x1000))
        chaves.extend(x for par in refs for x in par)
    return grupos,grade,datas,chaves,rodadas


def compor(pasta):
    regional=pasta/'brasil_regional.h'
    s=regional.read_text('utf8')
    trechos={
        '(!metro && v[5] > 256u)':'(!metro && !(v[0]==56320 && v[1]==57344 && v[3]==BRREG_STATE && '
                                    'v[5]==448 && v[6]==2 && v[7]==4) && v[5] > 256u)',
        '    if(config.league==50176 && config.group_sizes[g]!=4)return 0;':
        '    if(config.league==56320 && config.group_sizes[g]!=14)return 0;\n'
        '    if(config.league==50176 && config.group_sizes[g]!=4)return 0;',
        'static int br_mg_rank(':'#include "primera_c_native.h"\n\nstatic int br_mg_rank(',
        '    } else if (config->league==50176 || config->league==AUF_C_INICIAL || config->league==AUF_C_FINAL)':
        '    } else if (config->league==56320 && config->cup==57344) pc_ordena_grupo(groups[g],count);\n'
        '    else if (config->league==50176 || config->league==AUF_C_INICIAL || config->league==AUF_C_FINAL)',
        '      int valid = 1;\n      for (int t = 0; t < stage->count; t++) {':
        '      int valid = 1;\n'
        '      if (pc_config(config)) valid=pc_series(config,r,ranks,previous,pairings);\n'
        '      else for (int t = 0; t < stage->count; t++) {',
        '          if (brreg_results(config, r, &champion, 0)) {':
            '          uint32_t primera_c[7];\n'
            '          if ((pc_config(config) && brreg_results(config,0,primera_c,0) && (champion=primera_c[6])) ||\n'
            '              (!pc_config(config) && brreg_results(config, r, &champion, 0))) {',
    }
    # A ordenação dos grupos é usada antes da definição das chaves.
    trechos['#include "primera_b.h"']='#include "primera_b.h"\nstatic void pc_ordena_grupo(br_row_t* g,unsigned n);'
    for a,b in trechos.items():
        check(s.count(a)==1,'Ponto de composição da Primera C divergente: '+a)
        s=s.replace(a,b)
    regional.write_text(s,'utf8')
    shutil.copy2(DIR/'primera_c_native.h',pasta/'primera_c_native.h')
    swiss=pasta/'fl26swiss.c'
    s=swiss.read_text('utf8')
    chave='if (cfg->active!=1 || cfg->ngroups<2'
    check(s.count(chave)==1,'Menu das duas zonas incompatível')
    swiss.write_text(s.replace(chave,'if ((cfg->active!=1 && !pc_config(cfg)) || cfg->ngroups<2'),'utf8')
    metro=pasta/'primera_b.h'
    s=metro.read_text('utf8')
    chave='.club=teams[rows[i].index],.pos=(int)i'
    check(s.count(chave)==1,'Tabela da Primera B divergente')
    metro.write_text(s.replace(chave,chave+',.pts=rows[i].points'),'utf8')


def conferir(dll,projetar):
    _,g,d,c,_=configurar(projetar)
    lib=ctypes.CDLL(str(dll.resolve(strict=True)))
    try:
        for nome,v,n in [('brgrid',g,448),('br_dates',d,1),('brregional',c,4)]:
            registrar=getattr(lib,'fl26_swiss_'+nome)
            check(registrar((ctypes.c_uint32*len(v))(*v),len(v))==n,'Estrutura recusada: '+nome)
    finally:
        FreeLibrary(lib._handle)


def publicar(candidata,anterior,fonte):
    check(candidata.is_relative_to(PROJECT/'.work') or
          (candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2')),
          'Selecione a candidata de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    destinos=[p/'fl26brasil.dll' for p in (mod,editor)]
    check(all(p.read_bytes()==(anterior/p.name).read_bytes() for p in destinos),'Composição de origem divergente')
    dll=fonte/'fl26brasil.dll'
    conferir(dll,True)
    raw=(mundo/'fl26world.txt').read_bytes()
    check(raw==(mod/'fl26world.txt').read_bytes(),'Receitas divergentes')
    grupos,grade,datas,chaves,rodadas=configurar(True)
    lujan=IDS[290]
    linhas=raw.decode('utf8').splitlines()
    substituidas=0
    for i,linha in enumerate(linhas):
        if linha.startswith('xline fl26_swiss_brregional 335 1359 '):
            v=linha.split()
            check('73368' in v and str(lujan) not in v,'Campo antigo da Primera B divergente')
            linhas[i]=' '.join(str(lujan) if q=='73368' else q for q in v)
            substituidas+=1
    check(substituidas==1,'A receita deve conter um Reducido da Primera B')
    i,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    nums=lambda v:' '.join(map(str,v))
    linhas[i]+=' '+nums(datas)
    i,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days ')]
    desvios=[v for n,d,a,b in rodadas if d!=datas[1+n] for v in (REGULAR,a,b,datas[1+n],d)]
    linhas[i]+=' '+nums(desvios)
    linhas.extend((f'league {REGULAR} cid={CID} region=17 country=144 conf=4 slot=197 tier=4 above=335 '
                   f'promote=0 demote=0 clubs=28 legs=2 cal=1 kickoff={datas[2]} name=Primera C',
                   'xline fl26_swiss_brgrid '+nums(grade),'xline fl26_swiss_brregional '+nums(chaves),
                   f'lphase {REGULAR} {ELIMINATORIA} 2',f'lpname {ELIMINATORIA} Finais e Reducido'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    texto=(nl.join(linhas)+nl).encode()
    sys.path.insert(0,str(DIR.parent/'piramides'))
    from grades import validar_dll
    controles=validar_dll(dll,texto)
    nomes=('Competition','CompetitionRegulation','CompetitionEntry')
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,loader)
    try:
        import leaguebuilder as lb
        import mkleague as mk
        lb.W.set_cid_wide(True)
        tabelas=[mk.load(db,n+'.bin') for n in nomes]
        regulamentos=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
        check(CID not in index(db/'Competition.bin','Competition'),'CID da Primera C ocupado')
        reservados={52224,54272}
        par=adicionar_liga_pareada(mk,tabelas,set(regulamentos)|reservados,CID,17,'Primera C',
                                    'ARGENTINA_PRIMERA_C',sum(grupos,[]),'FL_335_LEAGUE',4,regulamentos[13],14)
        check(par==(REGULAR,ELIMINATORIA),'Orçamento de RIDs da Primera C divergente')
        for t,n in zip(tabelas[:2],nomes[:2],strict=True):
            tam=REC[n]
            t[:]=b''.join(sorted((t[i:i+tam] for i in range(0,len(t),tam)),key=KEYS[n]))
        entries=tabelas[2]
        tam=REC['CompetitionEntry']
        pos,=[i for i in range(0,len(entries),tam) if cid(entries[i:i+tam],8,11)==220 and u32(entries,i)==73368]
        entries[pos:pos+4]=lujan.to_bytes(4,'little')
        with TemporaryDirectory(dir=fonte.parent) as tmp:
            stage=Path(tmp)
            mk.write_tables(stage,*tabelas)
            novo=table_dir(stage)
            for n in REC:
                p=db/(n+'.bin')
                if not (novo/p.name).exists() and p.exists():
                    shutil.copy2(p,novo/p.name)
            (stage/'fl26world.txt').write_bytes(texto)
            validate(stage)
            for n in nomes:
                old=index(db/(n+'.bin'),n)
                new=index(novo/(n+'.bin'),n)
                alterados={k for k,r in old.items() if new.get(k)!=r}
                esperado={u32(entries,pos+4)} if n=='CompetitionEntry' else set()
                check(alterados==esperado,'Registros legados modificados em '+n)
            new=index(novo/'CompetitionEntry.bin','CompetitionEntry')
            c={u32(r,0) for r in new.values() if cid(r,8,11)==CID}
            b={u32(r,0) for r in new.values() if cid(r,8,11)==220}
            check(c==set(sum(grupos,[])) and len(b)==22 and not c&b and lujan in b,'Vínculo B/C divergente')
            dados={db/(n+'.bin'):(novo/(n+'.bin')).read_bytes() for n in nomes}
    finally:
        sys.meta_path.remove(loader)
    dados.update(dict.fromkeys((mundo/'fl26world.txt',mod/'fl26world.txt'),texto))
    dados.update(dict.fromkeys(destinos,dll.read_bytes()))
    rel={'cid':CID,'regulamentos':[REGULAR,ELIMINATORIA],'clubes':28,'partidas':448,'interzonais':84,
         'subiram':{'Luján':lujan,'Barrancas FC':IDS[1075]},'desceu':{'Ituzaingó':73368},
         'hipotese':'Usa as zonas de 2026 como referência. UAI Urquiza ocupa provisoriamente sua vaga na B até o segundo acesso.',
         'desvios_de_data':len(desvios)//5,'controle_dll':controles,'sha256':sha256(dll.read_bytes()).hexdigest()}
    conf=candidata/'Conferencia/ordem2/primera-c-argentina.json'
    dados[conf]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('bancada',type=Path)
    p.add_argument('--compor',action='store_true')
    p.add_argument('--publicar',nargs=2,type=Path,metavar=('CANDIDATA','FONTE_ANTERIOR'))
    a=p.parse_args()
    if a.publicar:
        candidata,anterior=(p.resolve(strict=True) for p in a.publicar)
        print(publicar(candidata,anterior,a.bancada.resolve(strict=True)))
    elif a.compor:
        compor(a.bancada)
    else:
        for projetar in (False,True):
            conferir(a.bancada,projetar)
        print('Primera C: 28 clubes, 448 jogos, 84 interzonais, 32 datas e quatro fases aceitas.')
