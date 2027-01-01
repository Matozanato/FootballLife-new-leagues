"""Instala 36 rodadas, duas rodas interzonais e as decisões da Primera Nacional."""
import argparse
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
from pacena import empacotar
from primera_nacional import EDICAO, replay

INTER=(1357,2381)
KO=3405


def cabecalho():
    j=EDICAO['jogos']['I']
    origem={i:rid for rid,z in zip((333,334),EDICAO['tabelas'],strict=True) for i,*_ in z}
    inter=[(origem[a],a,origem[b],b) for r,_,a,b,*_ in j if r==7]
    fases=[(0,*EDICAO['final'][:3],None)]
    fases.extend((1,*x[:3],None) for x in EDICAO['reduzido'][0])
    r2=EDICAO['reduzido'][1]
    for d,a,b,*_ in r2[:4]:
        volta,=[x[0] for x in r2[4:] if x[1:3]==[b,a]]
        fases.append((2,d,a,b,volta))
    def bloco(v):return '{'+','.join('{'+','.join(map(str,j))+'}' for j in v)+'}'
    return ('static const unsigned na_inter_2026[18][4]='+bloco(inter)+';\n'
            'static const unsigned na_ko_2026[][5]='+bloco((f,a,b,dia(d),dia(v) if v else 0) for f,d,a,b,v in fases)+';\n')


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    for nome in ('primera_nacional_runtime.h','primera_nacional_menu.h'):
        shutil.copy2(DIR/nome,saida)
    (saida/'primera_nacional_2026.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "federal_a_runtime.h"','#include "federal_a_runtime.h"\n#include "primera_nacional_runtime.h"'),
        ('brasil_regional.h','  fa_tick(year,day);','  fa_tick(year,day);\n  na_tick(year,day);'),
        ('brasil_grid.h','value==1369 ||','value==1369 || value==1357 || value==2381 ||'),
        ('fl26swiss.c','  if (fa_propria((uint16_t)reg) && reg!=fa_registrando) return 0;',
         '  if (fa_propria((uint16_t)reg) && reg!=fa_registrando) return 0;\n'
         '  if (na_ativa() && (reg==NA_KO || ((reg==NA_IA || reg==NA_IB) && reg!=na_registrando))) return 0;'),
        ('fl26swiss.c','#include "primera_auf_menu.h"','#include "primera_auf_menu.h"\n#include "primera_nacional_menu.h"'),
        ('fl26swiss.c','  if (cfg==&ur1_menu) return ur1_menu_tabelas();',
         '  if (cfg==&ur1_menu) return ur1_menu_tabelas();\n  if (cfg==&na_menu) return na_menu_tabelas();'),
        ('fl26swiss.c','  if (trfa_field(comp)) return &trfa_menu;',
         '  if (trfa_field(comp)) return &trfa_menu;\n  if ((comp==218 || comp==219) && na_ativa()) return &na_menu;'),
        ('brasil_engine.h','{64121,64121,64121,64121,64121,64121,64121}}',
         '{64121,64121,64121,64121,64121,64121,64121},{3405,3405,3405,3405,3405}}'),
        ('brasil_engine.h','{56,57,50,51,52,53,54}}','{56,57,50,51,52,53,54},{50,51,52,53,54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+15 && fa_ativa()) return FA_REV;',
         '  if (cp==BR_LOCAL_CP+15 && fa_ativa()) return FA_REV;\n'
         '  if (cp==BR_LOCAL_CP+16 && na_ativa()) return NA_KO;'),
        ('brasil_engine.h','  if (reg==FA_REV && fa_ativa()) return BR_LOCAL_CP+15;',
         '  if (reg==FA_REV && fa_ativa()) return BR_LOCAL_CP+15;\n'
         '  if (reg==NA_KO && na_ativa()) return BR_LOCAL_CP+16;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+15)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+16)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7};','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5};'),
    ):
        p=saida/nome;s=p.read_text('utf8');check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    di,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    fi,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for nome,rid in zip('AB',(333,334),strict=True):
        js=EDICAO['jogos'][nome]
        rod={r:i for i,r in enumerate(sorted({r for r,*_ in js}),1)}
        datas={r:min(dia(d) for rr,d,*_ in js if rr==r) for r in rod}
        # A AFA transferiu a rodada 4 de março para junho em 2026.
        datas[4]=dia('2026-03-07')
        check(all(a<b for a,b in zip(datas.values(),list(datas.values())[1:])),'Datas da Primera Nacional fora de ordem')
        grade=[rid,18|0x300,34,306]
        for r,d,a,b,*_ in js:
            grade.extend((rod[r],a,b))
            if datas[r]!=dia(d):ls[fi]+=f' {rid} {a} {b} {datas[r]} {dia(d)}'
        ls[di]+=' '+' '.join(map(str,(rid,34,*datas.values())))
        ls.append('xline fl26_swiss_brgrid '+' '.join(map(str,grade)))
    ids=[(a,b) for r,_,a,b,*_ in EDICAO['jogos']['I'] if r==7]
    for i,rid in enumerate(INTER):
        pares=set(ids[9*i:9*(i+1)])
        j=[(r,d,a,b) for r,d,a,b,*_ in EDICAO['jogos']['I'] if (a,b) in pares or (b,a) in pares]
        dias={r:min(dia(d) for rr,d,*_ in j if rr==r) for r in (7,25)}
        ls[di]+=' '+' '.join(map(str,(rid,2,*dias.values())))
        for r,d,a,b in j:
            if dias[r]!=dia(d):ls[fi]+=f' {rid} {a} {b} {dias[r]} {dia(d)}'
        ls.extend((f'lphase 333 {rid} 5', f'lpname {rid} Interzonales {i+1}'))
    ls.extend((f'lphase 333 {KO} 2',f'lpname {KO} Final y Reducido'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    arq=db/'CompetitionRegulation.bin';regs=index(arq,'CompetitionRegulation')
    check(not (set(INTER)|{KO})&regs.keys(),'Faixa da Primera Nacional ocupada')
    for rid,mod,n,nome in ((1357,333,18,'Interzonales 1'),(2381,333,18,'Interzonales 2'),(KO,1091,14,'Final y Reducido')):
        row=bytearray(regs[mod]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=218,0;row[11]=(row[11]&192)|n
        row[20:135]=nome.encode().ljust(115,b'\0');regs[rid]=bytes(row)
    for p in db.glob('*.bin'):
        if p==arq:(dest/p.name).write_bytes(empacotar(p,[regs[i] for i in sorted(regs)]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def publicar(candidata,palco,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata portátil de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    check(cfg[1].read_bytes()==raw and receita(raw)==novo,'Receita de publicação divergente')
    validate(m,palco)
    n='fl26brasil.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),'Composição anterior divergente')
    t='CompetitionRegulation.bin';dados=dict.fromkeys(cfg,novo)
    dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()));dados[table_dir(m)/t]=(table_dir(palco)/t).read_bytes()
    rel={'rids':[333,334,*INTER,KO],'fontes':EDICAO['fontes'],'projecoes':[replay(0),replay(1)],
         'controles':conferir(fonte/n,novo),'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}}
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_primera_nacional.py',fonte],
                         text=True,encoding='utf8',capture_output=True,check=True)
    rel['replay']=teste.stdout.splitlines()
    p=candidata/'Conferencia/ordem2/primera-nacional.json'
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
