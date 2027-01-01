"""Compõe o calendário anual e as chaves da Liga Profesional."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, index, table_dir, validate
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir as conferir_receita, gravar
from liga_profesional import DIR, EDICAO, ZONAS, calendarios, conferir
from pacena import empacotar

RIDS=(1054,2078)
DATAS=((22,28,35,42,49,56,63,70,77,84,91,98,105,112,119),
       (203,210,217,224,231,238,245,252,259,266,273,280,287,294,301))


def jogos():
    return EDICAO['apertura']+[[j[0]+16,*j[1:]] for j in EDICAO['clausura']]


def cabecalho():
    def v(xs):return '{'+','.join(map(str,xs))+'}'
    def grade(n,partidas):
        return v([30,30|0x300,n,len(partidas),*(i for p in partidas for i in p)])
    linhas=[f'static const uint32_t lpf_grade_2026[]={grade(32,[(r,a,b) for r,_,a,b,*_ in jogos()])};']
    for ano in (2027,2028):
        a,b=calendarios(EDICAO['clasicos'],ano==2028)
        linhas.append(f'static const uint32_t lpf_grade_{ano}[]='
                      +grade(30,[(r,h,v) for r,s in enumerate(a+b,1) for h,v in s])+';')
    linhas.append('static const uint32_t lpf_zonas[30][2]='+v(v((t,int(z=='B'))) for t,z in ZONAS.items())+';')
    linhas.append('static const uint32_t lpf_historico[30][5]='+v(v(x) for x in EDICAO['promedio'])+';')
    linhas.append('static const uint32_t lpf_matas[][5]='+v(v((s,f,a,b,dia(d))) for s,dados in enumerate(EDICAO['playoffs'])
                 for f,partidas in enumerate(dados) for d,a,b,*_ in partidas)+';')
    return '\n'.join((*linhas,''))


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    for n in ('liga_profesional_grade.h','liga_profesional_runtime.h'):shutil.copy2(DIR/n,saida)
    (saida/'liga_profesional_dados.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('fl26swiss.c','#include "brasil_grid.h"','#include "brasil_grid.h"\n#include "liga_profesional_grade.h"'),
        ('fl26swiss.c','enum { BR_FIXTURE_MAX = 4096 };','enum { BR_FIXTURE_MAX = 4608 };'),
        ('fl26swiss.c','    int grid = brgrid_write(ctx, id);',
         '    if (lpf_grade(id)) *(uint32_t*)((unsigned char*)ctx+OFF_LEGS)=2;\n    int grid = brgrid_write(ctx, id);'),
        ('fl26swiss.c','    int handled = brgrid_write(ctx, (uint16_t)reg);',
         '    if (lpf_grade((uint16_t)reg)) *(uint32_t*)((unsigned char*)ctx+OFF_LEGS)=2;\n'
         '    int handled = brgrid_write(ctx, (uint16_t)reg);'),
        ('fl26swiss.c','  const br_league_calendar_t* cal = 0;\n  unsigned versions = 0;',
         '  lpf_grade((uint16_t)reg);\n  const br_league_calendar_t* cal = 0;\n  unsigned versions = 0;'),
        ('fl26swiss.c','  if (ca_propria((uint16_t)reg)) return 0;',
         '  if (ca_propria((uint16_t)reg)) return 0;\n'
         '  if ((reg==LPF_AP || reg==LPF_CL) && lpf_campo_ativo()) return 0;'),
        ('brasil_regional.h','#include "copa_argentina_runtime.h"',
         '#include "liga_profesional_runtime.h"\n#include "copa_argentina_runtime.h"'),
        ('brasil_regional.h','  ca_tick(year,day);','  lpf_tick(year,day);\n  ca_tick(year,day);'),
        ('brasil_engine.h','{1083,2107,59,59,59,59,59}}',
         '{1083,2107,59,59,59,59,59},{1054,1054,1054,1054},{2078,2078,2078,2078}}'),
        ('brasil_engine.h','{50,50,50,51,52,53,54}}','{50,50,50,51,52,53,54},{51,52,53,54},{51,52,53,54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+17 && ca_ativa()) return CA_CUP;',
         '  if (cp==BR_LOCAL_CP+17 && ca_ativa()) return CA_CUP;\n'
         '  if (cp==BR_LOCAL_CP+18 && lpf_campo_ativo()) return LPF_AP;\n'
         '  if (cp==BR_LOCAL_CP+19 && lpf_campo_ativo()) return LPF_CL;'),
        ('brasil_engine.h','  if (reg==CA_CUP && ca_ativa()) return BR_LOCAL_CP+17;',
         '  if (reg==CA_CUP && ca_ativa()) return BR_LOCAL_CP+17;\n'
         '  if (reg==LPF_AP && lpf_campo_ativo()) return BR_LOCAL_CP+18;\n'
         '  if (reg==LPF_CL && lpf_campo_ativo()) return BR_LOCAL_CP+19;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+17)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+19)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5,7};',
         'paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5,7,4,4};'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    reg,=[k for k,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    fix,=[k for k,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    datas=[min(dia(d) for rr,d,*_ in jogos() if rr==r) for r in range(1,33)]
    datas[8]=dia('2026-03-05')
    check(all(a<b for a,b in zip(datas,datas[1:])),'Ordinais da LPF fora de ordem')
    ls[reg]+=' '+' '.join(map(str,(30,32,*datas,30,30,*DATAS[0],*DATAS[1])))
    for r,d,a,b,*_ in jogos():
        if dia(d)!=datas[r-1]:ls[fix]+=f' 30 {a} {b} {datas[r-1]} {dia(d)}'
    ls.extend(('lphase 30 1054 2','lphase 30 2078 2','lpname 1054 Playoffs Apertura','lpname 2078 Playoffs Clausura'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    p=db/'CompetitionRegulation.bin';regs=index(p,'CompetitionRegulation')
    check(not regs.keys()&set(RIDS),'Faixa da LPF ocupada')
    for rid,nome in zip(RIDS,('Playoffs Apertura','Playoffs Clausura'),strict=True):
        row=bytearray(regs[59]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=22,0;row[11]=(row[11]&192)|16
        row[20:135]=nome.encode().ljust(115,b'\0');regs[rid]=bytes(row)
    for f in db.glob('*.bin'):
        if f==p:(dest/f.name).write_bytes(empacotar(f,[regs[i] for i in sorted(regs)]))
        else:shutil.copy2(f,dest/f.name)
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
    t='CompetitionRegulation.bin';dados=dict.fromkeys(cfg,novo)
    dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()));dados[table_dir(m)/t]=(table_dir(palco)/t).read_bytes()
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_liga_profesional.py',fonte],
                         text=True,encoding='utf8',capture_output=True,check=True)
    rel={'cid':22,'rids':[30,*RIDS],'fontes':EDICAO['fontes'],'ajuste_arquivo':EDICAO['ajuste_tabela_anual'],
         'abertura':conferir(),'controles':conferir_receita(fonte/n,novo),'replay':teste.stdout.splitlines(),
         'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}}
    p=candidata/'Conferencia/ordem2/liga-profesional.json'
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
