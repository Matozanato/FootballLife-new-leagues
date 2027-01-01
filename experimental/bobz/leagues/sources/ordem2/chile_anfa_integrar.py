"""Instala as grades e chaves da Tercera A e B na bancada."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from caliente_integrar import DIR, ZIG, dia
from caliente_publicar import conferir, gravar
from chile_anfa import EDICAO, apurar
from chile_anfa_elencos import completar
from pacena import empacotar

KO={1349:(205,4),1451:(542,2),2475:(542,2),3499:(542,2),4523:(542,2),5547:(542,2)}


def cabecalho():
    return 'static const uint32_t anfa_b_2026[2][14]={' + ','.join(
        '{'+','.join(str(j[0]) for j in EDICAO['tabelas'][g])+'}' for g in 'NS')+'};\n'


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    for nome in ('chile_anfa_runtime.h','chile_anfa_menu.h'):
        shutil.copy2(DIR/nome,saida/nome)
    (saida/'chile_anfa_2026.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "supercopa_chile_runtime.h"','#include "supercopa_chile_runtime.h"\n#include "chile_anfa_runtime.h"'),
        ('brasil_regional.h','  chsc_tick(year,day);','  chsc_tick(year,day);\n  anfa_tick(year,day);'),
        ('brasil_engine.h','{613,613},{1091}}','{613,613},{1091},{1349,1349,1349,1349,1349},{1451,4523,5547,2475,3499}}'),
        ('brasil_engine.h','{52,54},{54}}','{52,54},{54},{50,51,52,54,53},{54,52,52,51,51}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+3 && ch1_ativo()) return CH1_DESEMPATE;',
         '  if (cp==BR_LOCAL_CP+3 && ch1_ativo()) return CH1_DESEMPATE;\n'
         '  if (cp==BR_LOCAL_CP+4 && anfa_ativa()) return ANFA_A_CHAVE;\n'
         '  if (cp==BR_LOCAL_CP+5 && anfa_ativa()) return ANFA_B_TITULO;'),
        ('brasil_engine.h','  if (reg==CH1_DESEMPATE && ch1_ativo()) return BR_LOCAL_CP+3;',
         '  if (reg==CH1_DESEMPATE && ch1_ativo()) return BR_LOCAL_CP+3;\n'
         '  if (reg==ANFA_A_CHAVE && anfa_ativa()) return BR_LOCAL_CP+4;\n'
         '  if (reg==ANFA_B_TITULO && anfa_ativa()) return BR_LOCAL_CP+5;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+3)', 'if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+5)'),
        ('brasil_engine.h','paginas[]={6,2,2,1};','paginas[]={6,2,2,1,5,5};'),
        ('fl26swiss.c','  if (chcup_proprio((uint16_t)reg) && reg!=chcup_registrando) return 0;',
         '  if (chcup_proprio((uint16_t)reg) && reg!=chcup_registrando) return 0;\n'
         '  if (anfa_proprio((uint16_t)reg)) return 0;'),
        ('fl26swiss.c','#include "copa_chile_nacional_menu.h"',
         '#include "copa_chile_nacional_menu.h"\n#include "chile_anfa_menu.h"'),
        ('fl26swiss.c','  if (trfa_field(comp)) return &trfa_menu;',
         '  if (trfa_field(comp)) return &trfa_menu;\n'
         '  if (comp==542 && anfa_ativa() && br_reg_matches(ANFA_B,orc_cal_year(),NULL)) return &anfa_menu;'),
        ('fl26swiss.c','  if (cfg==&trfa_menu) return trfa_tables();',
         '  if (cfg==&trfa_menu) return trfa_tables();\n  if (cfg==&anfa_menu) return anfa_ve_tabelas();'),
        ('fl26swiss.c','      if (it.en && cp >= CP_BR_BASE)',
         '      if (it.en && cp >= CP_BR_BASE && cp < BR_LOCAL_CP)'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def compor_join(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    p=saida/'fl26join.c'
    s=p.read_text('utf8')
    anterior='    uint32_t segunda[3], ascenso[16];'
    novo='''    if (p->up==325 && p->low==427) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*anfa_read_fn)(int,uint32_t*,int);
      anfa_read_fn anfa=layer?(anfa_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_anfa_movimentos"):NULL;
      /* The zonal format needs ANFA admission to settle the vacant places together. */
      if (anfa && anfa(calendar_closing_year(game_date())-1,NULL,0)>=0) continue;
    }
'''
    check(s.count(anterior)==1,'Ponto de virada ANFA divergente')
    p.write_text(s.replace(anterior,novo+anterior),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26join.dll',
                    'fl26join.c','-lkernel32'],cwd=saida,check=True)


def diretivas(rid,campos):
    jogos=sorted(j for g in campos for j in EDICAO['jogos'][g])
    grade=[rid,(14*len(campos))|0x300,26,len(jogos)]
    dias={r:min(dia(j[1]) for j in jogos if j[0]==r) for r in range(1,27)}
    # Datas de reposição podem aparecer depois de uma rodada posterior.
    for r in range(25,0,-1):dias[r]=min(dias[r],dias[r+1]-1)
    check(dias[1]>=0,'Calendário anterior ao ano da edição')
    mudancas=[]
    for r,data,a,b,*_ in jogos:
        grade.extend((r,a,b))
        if dias[r]!=dia(data):mudancas.extend((rid,a,b,dias[r],dia(data)))
    return grade,[rid,26,*dias.values()],mudancas


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('league 325 ')]
    check(' kickoff=201 ' in ls[i],'Kickoff da A anterior divergente')
    ls[i]=ls[i].replace(' kickoff=201 ',' kickoff=99 ')
    i,=[i for i,l in enumerate(ls) if l.startswith('league 427 ')]
    check(' legs=1 kickoff=187 ' in ls[i],'Estrutura da B anterior divergente')
    ls[i]=ls[i].replace(' legs=1 kickoff=187 ',' legs=2 kickoff=106 ')
    ca,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    fi,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for prefixo in ('xline fl26_swiss_rshape ','jline fl26_join_rshape '):
        i,=[i for i,l in enumerate(ls) if l.startswith(prefixo)]
        ls[i]+=' 427 2026 28 2'
    for rid,grupos in ((325,'A'),(427,'NS')):
        g,d,p=diretivas(rid,grupos)
        ls.append('xline fl26_swiss_brgrid '+' '.join(map(str,g)))
        ls[ca]+=' '+' '.join(map(str,d));ls[fi]+=' '+' '.join(map(str,p))
    ls.extend(('lphase 325 1349 2','lphase 427 1451 2','lpname 1349 Ascenso y promoción','lpname 1451 Definiciones'))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(ls)+sep).encode()


def montar(candidata,palco):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo);dest=table_dir(palco)
    dest.mkdir(parents=True)
    r=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    e=index(db/'CompetitionEntry.bin','CompetitionEntry')
    for cid_,campos in ((205,'A'),(542,'NS')):
        fisicos=[u32(j,0) for j in e.values() if cid(j,8,11)==cid_]
        campos_reais=[j[0] for g in campos for j in EDICAO['tabelas'][g]]
        check(len(fisicos)==len(campos_reais) and set(fisicos)==set(campos_reais),'Inscritos ANFA divergentes')
    check(not KO.keys()&r.keys(),'Faixa ANFA ocupada')
    for rid,(dono,tamanho) in KO.items():
        row=bytearray(r[1091]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=dono&255,dono>>8;row[11]=(row[11]&192)|tamanho
        row[20:135]=b'Tercera A Fase Final'.ljust(115,b'\0') if dono==205 else b'Tercera B Fase Final'.ljust(115,b'\0')
        r[rid]=bytes(row)
    for p in db.glob('*.bin'):
        if p.name=='CompetitionRegulation.bin':(dest/p.name).write_bytes(empacotar(p,[r[k] for k in sorted(r)]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    elencos=completar(candidata,palco)
    validate(mundo,palco)
    rel={'rids':list(KO),'campos':{g:[j[0] for j in EDICAO['tabelas'][g]] for g in 'ANS'},
         'historico':apurar(),'fontes':EDICAO['fontes'],'total_elencos':{k:elencos[k] for k in ('reais','procedurais')}}
    (palco/'chile-anfa.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel


def publicar(candidata,palco,fontes,anterior,join,join_anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    sider=candidata/'SiderAddons';mundo=sider/'livecpk/_FL26Brasil';conf=candidata/'Conferencia/ordem2'
    receitas=(sider/'modules/fl26world.txt',mundo/'fl26world.txt')
    orig=receitas[0].read_bytes();rec=(palco/'fl26world.txt').read_bytes()
    check(orig==receitas[1].read_bytes() and receita(orig).splitlines()[3:]==rec.splitlines()[3:],
          'Receita de publicação divergente')
    validate(mundo,palco)
    dados=dict.fromkeys(receitas,rec)
    for nome,ant,novo in (('fl26brasil.dll',anterior,fontes),('fl26join.dll',join_anterior,join)):
        destinos=(sider/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
        before=(ant/nome).read_bytes()
        check(all(p.read_bytes()==before for p in destinos),'Composição anterior divergente '+nome)
        dados.update(dict.fromkeys(destinos,(novo/nome).read_bytes()))
    for tab in ('CompetitionRegulation','Player','PlayerAssignment'):
        nome=tab+'.bin';dados[table_dir(mundo)/nome]=(table_dir(palco)/nome).read_bytes()
    for nome in ('clubes-chile-anfa.csv','cadastros-chile-anfa.json'):
        dados[conf/nome]=(palco/nome).read_bytes()
    rel=json.loads((palco/'chile-anfa.json').read_bytes())
    rel['validacao']=conferir(fontes/'fl26brasil.dll',rec)
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_chile_anfa.py',fontes],
                         text=True,capture_output=True,encoding='utf8',check=True)
    rel['replay']=teste.stdout.splitlines()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    rel['limites']=['A ANFA exige candidatura e admissão. As duas promoções profissionais e as seis vagas da B ainda dependem das decisões de 2027.',
                    'O fechamento conserva os classificados simulados para janeiro. A receita suprime a troca genérica enquanto a admissão estiver pendente.',
                    'O desempate de três ou mais clubes no mesmo corte fica condicionado à fórmula da ANFA.',
                    'A validação de menu em execução depende de autorização específica.']
    dados[conf/'chile-anfa.json']=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true')
    p.add_argument('--join',action='store_true')
    a=p.parse_args()
    if a.banco:print(montar(a.anterior.resolve(strict=True),a.saida.resolve()))
    elif a.join:compor_join(a.anterior.resolve(strict=True),a.saida.resolve())
    else:compor(a.anterior.resolve(strict=True),a.saida.resolve())
