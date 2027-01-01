"""Instala a fase profissional, a preliminar e a chave da Copa AUF no CID 442."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from copa_auf import DIR, EDICAO, apurar, campo, vencedor
from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar
from pacena import empacotar
from test_campos_seriados import testar as ler_blocos

CID=442
RIDS=(1568,2592,3616)
CORTES=((CID,2026,1568,1,24,44),(CID,2026,2592,25,8,44),(CID,2026,3616,33,12,44))


def cabecalho():
    def v(xs):return '{'+','.join(map(str,xs))+'}'
    def mat(vs):return v(v(x) for x in vs)
    prof,c,outros=campo()
    dados=EDICAO['chaves']
    grupos=sorted((r,prof.index(a),prof.index(b)) for g in EDICAO['grupos'] for r,_,a,b,*_ in g['jogos'])
    ref={'prof':dados['profissional'],'am':dados['amador'],'o':dados['oitavas'],
         'q':dados['quartas'],'s':dados['semis'],'c':dados['pre_c']}
    l=[f'static const uint32_t aucup_prof[24]={v(prof)};',
       f'static const uint32_t aucup_c_2026[8]={v(c)};',
       f'static const uint32_t aucup_outras[12]={v(outros)};',
       f'static const uint8_t aucup_grade_base[36][3]={mat(grupos)};']
    for k in ('prof','am','o'):
        n=2*len(ref[k]);l.append(f'static const uint32_t aucup_c_{k}[{n}]={v(t for m in ref[k] for t in m[1:3])};')
    for k in ('q','s'):
        src=[vencedor(j) for j in ref['o' if k=='q' else 'q']]
        n=len(ref[k])*2;l.append(f'static const uint8_t aucup_{k}_pos[{n}]={v(src.index(t) for j in ref[k] for t in j[1:3])};')
    for k,jogos in ref.items():
        l.append(f'static const uint16_t aucup_d_{k}[{len(jogos)}][2]={mat((dia(j[0]),0) for j in jogos)};')
    l.append('static const uint16_t aucup_d_f[1][2]='+mat([(dia(EDICAO['final_prevista']),0)])+';')
    return '\n'.join((*l,''))


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    for nome in ('copa_auf_runtime.h','copa_auf_menu.h'):shutil.copy2(DIR/nome,saida/nome)
    (saida/'copa_auf_2026.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "superliga_colombia_runtime.h"','#include "superliga_colombia_runtime.h"\n#include "copa_auf_runtime.h"'),
        ('brasil_regional.h','  col_super_tick(year,day);','  col_super_tick(year,day);\n  aucup_tick(year,day);'),
        ('brasil_grid.h','value==1364','value==1568 || value==1364'),
        ('brasil_engine.h','{3412,3412,3412,3412},{131}}','{3412,3412,3412,3412},{131},{2592,3616,544,544,544,544,544}}'),
        ('brasil_engine.h','{50,51,52,54},{54}}','{50,51,52,54},{54},{50,50,50,51,52,53,54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+8 && col_super_ativa()) return COL_SUPER;',
         '  if (cp==BR_LOCAL_CP+8 && col_super_ativa()) return COL_SUPER;\n'
         '  if (cp==BR_LOCAL_CP+9 && aucup_ativa()) return AUCUP;'),
        ('brasil_engine.h','  if (reg==COL_SUPER && col_super_ativa()) return BR_LOCAL_CP+8;',
         '  if (reg==COL_SUPER && col_super_ativa()) return BR_LOCAL_CP+8;\n'
         '  if (reg==AUCUP && aucup_ativa()) return BR_LOCAL_CP+9;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+8)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+9)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1};','paginas[]={6,2,2,1,5,5,7,4,1,7};'),
        ('fl26swiss.c','static int col_super_ativa(void);',
         'static int aucup_ativa(void);\nstatic uint32_t aucup_campeao(int ano);\nstatic int col_super_ativa(void);'),
        ('fl26swiss.c','  if (reg==131 && col_super_ativa()) return col_super_campeao(orc_cal_year());',
         '  if (reg==131 && col_super_ativa()) return col_super_campeao(orc_cal_year());\n'
         '  if (reg==544 && aucup_ativa()) return aucup_campeao(orc_cal_year());'),
        ('fl26swiss.c','(reg==131 && col_super_ativa())) return winner_now(reg);',
         '(reg==131 && col_super_ativa()) || (reg==544 && aucup_ativa())) return winner_now(reg);'),
        ('fl26swiss.c','  if (reg==COL_SUPER && col_super_ativa()) return 0;',
         '  if (reg==COL_SUPER && col_super_ativa()) return 0;\n'
         '  if (aucup_propria((uint16_t)reg) && reg!=aucup_registrando) return 0;'),
        ('fl26swiss.c','#include "colombia_ascenso_menu.h"','#include "colombia_ascenso_menu.h"\n#include "copa_auf_menu.h"'),
        ('fl26swiss.c','  if (cfg==&betcup_menu) return betcup_tabelas();',
         '  if (cfg==&betcup_menu) return betcup_tabelas();\n  if (cfg==&aucup_menu) return aucup_menu_tabelas();'),
        ('fl26swiss.c','  if (trfa_field(comp)) return &trfa_menu;',
         '  if (trfa_field(comp)) return &trfa_menu;\n'
         '  if (comp==442 && aucup_ativa() && br_reg_matches(AUCUP_G,orc_cal_year(),NULL)) return &aucup_menu;'),
    ):
        p=saida/nome;s=p.read_text('utf8');check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    j,=[j for j,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    jogos=[p for d in EDICAO['grupos'] for p in d['jogos']]
    dias={r:min(dia(d) for rd,d,*_ in jogos if rd==r) for r in range(1,4)}
    ls[i]+=' '+' '.join(map(str,(1568,3,*dias.values())))
    for r,d,a,b,*_ in jogos:
        if dia(d)!=dias[r]:ls[j]+=' '+' '.join(map(str,(1568,a,b,dias[r],dia(d))))
    for prefixo in ('xline fl26_swiss_rshape ','jline fl26_join_rshape '):
        idx,=[k for k,l in enumerate(ls) if l.startswith(prefixo)]
        check(len(ls[idx].split()[2:])<32,'Sem vagas na diretiva de formato')
        ls[idx]+=' 1568 2026 24 1'
    i,=[i for i,l in enumerate(ls) if l.startswith('league 227 ')]
    check(' cup=544 ' in ls[i] and ' cupall=1 ' in ls[i],'Origem da copa divergente')
    ls[i]=ls[i].replace(' cupall=1 ',' ')
    i,=[i for i,l in enumerate(ls) if l.startswith('jline fl26_join_chain_fields ')]
    fila=ls[i].split();fila.remove('544');ls[i]=' '.join(fila)
    ls.extend('fieldblock '+' '.join(map(str,v)) for v in CORTES)
    ls.extend(('lphase 544 544 2','lpname 544 Eliminatorias'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    r=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    e=index(db/'CompetitionEntry.bin','CompetitionEntry')
    times=[i for f in campo() for i in f]
    check(set(times)<=index(db/'Team.bin','Team').keys() and not r.keys()&set(RIDS),'Abertura ou RIDs divergentes')
    for rid,tipo,n,nome in zip(RIDS,(4,3,3),(24,8,12),('Fase de grupos','Clasificatoria C','Equipos amateur y OFI'),strict=True):
        row=bytearray(r[227 if tipo==4 else 544]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|n
        row[20:135]=nome.encode().ljust(115,b'\0')
        r[rid]=bytes(row)
    orig=sorted((row for row in e.values() if cid(row,8,11)==CID),key=lambda v:v[9])
    check([p[9] for p in orig]==list(range(1,31)),'Campo original divergente')
    maior=max(e)
    for i,t in enumerate(times,1):
        num=u32(orig[i-1],4) if i<=30 else maior+i-30
        row=bytearray(orig[i-1] if i<=30 else orig[0]);row[9]=i
        struct.pack_into('<II',row,0,t,num);e[num]=bytes(row)
    for p in db.glob('*.bin'):
        if p.name in ('CompetitionRegulation.bin','CompetitionEntry.bin'):
            tab=r if p.name=='CompetitionRegulation.bin' else e
            (dest/p.name).write_bytes(empacotar(p,[tab[i] for i in sorted(tab)]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)
    rel={'cid':CID,'rids':[*RIDS,544],'inscritos':times,'blocos':CORTES,'historico':apurar(),'fontes':EDICAO['fontes']}
    (palco/'copa-auf.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel


def publicar(candidata,palco,fontes,anterior,join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    sider=candidata/'SiderAddons';mundo=sider/'livecpk/_FL26Brasil'
    receitas=(sider/'modules/fl26world.txt',mundo/'fl26world.txt')
    orig=receitas[0].read_bytes();rec=(palco/'fl26world.txt').read_bytes()
    check(orig==receitas[1].read_bytes() and receita(orig)==rec,'Receita de publicação divergente')
    validate(mundo,palco)
    nome='fl26brasil.dll'
    dll=(sider/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
    check(all(p.read_bytes()==(anterior/nome).read_bytes() for p in dll),'Composição anterior divergente')
    check((sider/'modules/fl26join.dll').read_bytes()==(join/'fl26join.dll').read_bytes(),'Join de origem divergente')
    rel=json.loads((palco/'copa-auf.json').read_bytes())
    vetores=ler_blocos(join,palco,rel['blocos'],sider/'modules/brasil_config.lua')
    check([c for v in vetores for c in v[6:]]==rel['inscritos'],'Leitura do campo de abertura divergiu')
    rel['validacao']=conferir(fontes/nome,rec)
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_copa_auf.py',fontes],
                         text=True,capture_output=True,encoding='utf8',check=True)
    rel['replay']=teste.stdout.splitlines()
    dados=dict.fromkeys(receitas,rec)
    dados.update(dict.fromkeys(dll,(fontes/nome).read_bytes()))
    for tab in ('CompetitionRegulation','CompetitionEntry'):
        n=tab+'.bin';dados[table_dir(mundo)/n]=(table_dir(palco)/n).read_bytes()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    rel['limites']=['Os campos de 2026 seguem o sorteio daquele ano. Os 44 registros físicos incluem os quatro clubes eliminados na preliminar da C.',
                    'A edição seguinte usa a primeira roda da elite como referência para os potes até a apuração do Intermedio entrar na carreira.',
                    'A chave amadora futura requer as quatro vagas da C, duas da D e dez da OFI. As janelas de 2026 servem de referência.',
                    'O desempate integral na fronteira de uma vaga aguarda critério complementar. Sede neutra e fluxo no jogo dependem de verificação autorizada.',
                    'A data de 05/12 segue a janela divulgada. A segunda semifinal e a final têm placares simulados na bancada.']
    p=candidata/'Conferencia/ordem2/copa-auf.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path);p.add_argument('--banco',action='store_true')
    a=p.parse_args();orig=a.anterior.resolve(strict=True);dst=a.saida.resolve()
    if a.banco:print(montar(orig,dst))
    else:compor(orig,dst)
