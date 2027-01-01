"""Compõe as duas fases de entrada e as finais da Copa BetPlay no CID 123."""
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
from copa_colombia import EDICAO, GRADE, PARES, VAGAS, apurar
from pacena import empacotar
from test_campos_seriados import testar as ler_blocos

CID=123
GRUPO,PRE,O,OH=1150,2174,3198,4222
RIDS={GRUPO:(4,20,'Fase 1A · Grupos'),PRE:(3,16,'Fase 1B · Llaves'),
      O:(3,14,'Octavos de final'),OH:(3,2,'Último octavo de final')}
CORTES=((CID,2026,GRUPO,1,20,36),(CID,2026,PRE,21,16,36))


def chaves():
    a=apurar();e=EDICAO['eliminatorias']
    def localizar(v,c):
        return next(m for m in v if set(m[1:3])==set(c))
    o=[localizar(e['oitavas'],(a['vencedores_1b'][k],a['grupos'][v])) for k,v in zip('ABCDEFGH',VAGAS,strict=True)]
    q=[localizar(e['quartas'],(a['oitavas'][i],a['oitavas'][i+1])) for i in (0,2,4,6)]
    s=[[m for m in e['semis'] if set(m[1:3])==set(a['quartas'][i:i+2])] for i in (0,2)]
    return list(e['fase1b'].values()),o,q,s,e['final']


def cabecalho():
    def vetor(a):return '{'+','.join(map(str,a))+'}'
    def matriz(a):return vetor(vetor(v) for v in a)
    p,o,q,s,f=chaves()
    trocar=lambda l: [dia(l[0]),0]
    return '\n'.join([
        'static const uint8_t betcup_g[5][4]='+matriz([*a,*b] for a,b in GRADE)+';',
        'static const uint8_t betcup_p[8][2]='+matriz(PARES)+';',
        'static const uint8_t betcup_v[8]='+vetor('ABCD'.index(k[0])*2+int(k[1])-1 for k in VAGAS)+';',
        'static const uint16_t betcup_d_pre[8][2]='+matriz([dia(j[0]) for j in l] for l in p)+';',
        'static const uint16_t betcup_d_o[8][2]='+matriz(map(trocar,o))+';',
        'static const uint16_t betcup_d_q[4][2]='+matriz(map(trocar,q))+';',
        'static const uint16_t betcup_d_s[2][2]='+matriz([dia(j[0]) for j in l] for l in s)+';',
        'static const uint16_t betcup_d_f[1][2]='+matriz([[dia(j[0]) for j in f]])+';',
        'static const uint32_t betcup_mandos[][3]='+matriz([*j[1:3],flag]
                            for l,flag in ((o+q,0),([s[0][0],s[1][0],f[0]],1)) for j in l)+';',
        ''])


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    for nome in ('copa_colombia_runtime.h','copa_colombia_menu.h'):
        shutil.copy2(DIR/nome,saida/nome)
    (saida/'copa_colombia_2026.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "chile_anfa_runtime.h"','#include "chile_anfa_runtime.h"\n#include "copa_colombia_runtime.h"'),
        ('brasil_regional.h','  anfa_tick(year,day);','  anfa_tick(year,day);\n  betcup_tick(year,day);'),
        ('brasil_grid.h','value==1092','value==1150 || value==1092'),
        ('brasil_engine.h','{1451,4523,5547,2475,3499}}','{1451,4523,5547,2475,3499},{2174,2174,3198,4222,126,126,126}}'),
        ('brasil_engine.h','{54,52,52,51,51}}','{54,52,52,51,51},{50,51,50,50,51,52,54}}'),
        ('brasil_engine.h','br_chile_pg[][6]','br_chile_pg[][7]'),
        ('brasil_engine.h','br_chile_kind[][6]','br_chile_kind[][7]'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+5 && anfa_ativa()) return ANFA_B_TITULO;',
         '  if (cp==BR_LOCAL_CP+5 && anfa_ativa()) return ANFA_B_TITULO;\n'
         '  if (cp==BR_LOCAL_CP+6 && betcup_ativa()) return BETCUP;'),
        ('brasil_engine.h','  if (reg==ANFA_B_TITULO && anfa_ativa()) return BR_LOCAL_CP+5;',
         '  if (reg==ANFA_B_TITULO && anfa_ativa()) return BR_LOCAL_CP+5;\n'
         '  if (reg==BETCUP && betcup_ativa()) return BR_LOCAL_CP+6;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+5)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+6)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5};','paginas[]={6,2,2,1,5,5,7};'),
        ('fl26swiss.c','static int chcup_ativo(void);',
         'static int betcup_ativa(void);\nstatic uint32_t betcup_campeao(int ano);\nstatic int chcup_ativo(void);'),
        ('fl26swiss.c','  if (reg==68 && chcup_ativo()) return chcup_campeao(orc_cal_year());',
         '  if (reg==68 && chcup_ativo()) return chcup_campeao(orc_cal_year());\n'
         '  if (reg==126 && betcup_ativa()) return betcup_campeao(orc_cal_year());'),
        ('fl26swiss.c','(reg==68 && chcup_ativo())) return winner_now(reg);',
         '(reg==68 && chcup_ativo()) || (reg==126 && betcup_ativa())) return winner_now(reg);'),
        ('fl26swiss.c','  if (anfa_proprio((uint16_t)reg)) return 0;',
         '  if (anfa_proprio((uint16_t)reg)) return 0;\n'
         '  if (betcup_proprio((uint16_t)reg) && reg!=betcup_registrando) return 0;'),
        ('fl26swiss.c','#include "chile_anfa_menu.h"','#include "chile_anfa_menu.h"\n#include "copa_colombia_menu.h"'),
        ('fl26swiss.c','  if (cfg==&anfa_menu) return anfa_ve_tabelas();',
         '  if (cfg==&anfa_menu) return anfa_ve_tabelas();\n  if (cfg==&betcup_menu) return betcup_tabelas();'),
        ('fl26swiss.c','  if (trfa_field(comp)) return &trfa_menu;',
         '  if (trfa_field(comp)) return &trfa_menu;\n'
         '  if (comp==BETCUP_CID && betcup_ativa() && br_reg_matches(BETCUP_G,orc_cal_year(),NULL)) return &betcup_menu;'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def campo():
    grupos=[t for d in EDICAO['grupos'].values() for t in d['ranking']]
    pre=[t for j in EDICAO['eliminatorias']['fase1b'].values() for t in j[0][1:3]]
    check(len(set(grupos+pre))==36,'Inscrições da fase de entrada repetidas')
    return grupos+pre


def receita(raw):
    ls=raw.decode('utf8').splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    j,=[j for j,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    jogos=[p for d in EDICAO['grupos'].values() for p in d['jogos']]
    dias={r:min(dia(d) for rd,d,*_ in jogos if rd==r) for r in range(1,6)}
    ls[i]+=' '+' '.join(map(str,(GRUPO,5,*dias.values())))
    for r,d,a,b,*_ in jogos:
        if dia(d)!=dias[r]:ls[j]+=' '+' '.join(map(str,(GRUPO,a,b,dias[r],dia(d))))
    for prefixo in ('xline fl26_swiss_rshape ','jline fl26_join_rshape '):
        idx,=[idx for idx,l in enumerate(ls) if l.startswith(prefixo)]
        check(len(ls[idx].split()[2:])<32,'Sem vagas na diretiva de formato')
        ls[idx]+=' 1150 2026 20 1'
    ls.extend('fieldblock '+' '.join(map(str,v)) for v in CORTES)
    ls.extend(('lphase 126 126 2','lpname 126 Eliminatorias'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    r=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    e=index(db/'CompetitionEntry.bin','CompetitionEntry')
    times=campo()
    fisicos={u32(row,0) for row in e.values() if cid(row,8,11) in (122,226)}
    check(fisicos==set(times) and not r.keys()&RIDS.keys(),'Banco original da Copa BetPlay divergente')
    for rid,(tipo,n,nome) in RIDS.items():
        row=bytearray(r[340 if tipo==4 else 126]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID,0;row[11]=(row[11]&192)|n
        row[20:135]=nome.encode().ljust(115,b'\0')
        r[rid]=bytes(row)
    orig=sorted((row for row in e.values() if cid(row,8,11)==CID),key=lambda v:v[9])
    check([p[9] for p in orig]==list(range(1,21)),'Campo original divergente')
    maior=max(e)
    for i,t in enumerate(times,1):
        num=u32(orig[i-1],4) if i<=20 else maior+i-20
        row=bytearray(orig[i-1] if i<=20 else orig[0]);row[9]=i
        struct.pack_into('<II',row,0,t,num);e[num]=bytes(row)
    for p in db.glob('*.bin'):
        if p.name in ('CompetitionRegulation.bin','CompetitionEntry.bin'):
            m=r if p.name=='CompetitionRegulation.bin' else e
            (dest/p.name).write_bytes(empacotar(p,[m[i] for i in sorted(m)]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)
    res={'cid':CID,'rids':[*RIDS,126],'inscritos':times,'blocos':CORTES,'historico':apurar(),'fontes':EDICAO['fontes']}
    (palco/'copa-colombia.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n','utf8')
    return res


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
    rel=json.loads((palco/'copa-colombia.json').read_bytes())
    vetores=ler_blocos(join,palco,rel['blocos'],sider/'modules/brasil_config.lua')
    check([c for v in vetores for c in v[6:]]==campo(),'Leitura do campo de abertura divergiu')
    rel['validacao']=conferir(fontes/nome,rec)
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_copa_colombia.py',fontes],
                         text=True,capture_output=True,encoding='utf8',check=True)
    rel['replay']=teste.stdout.splitlines()
    dados=dict.fromkeys(receitas,rec)
    dados.update(dict.fromkeys(dll,(fontes/nome).read_bytes()))
    for tab in ('CompetitionRegulation','CompetitionEntry'):
        n=tab+'.bin';dados[table_dir(mundo)/n]=(table_dir(palco)/n).read_bytes()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    rel['limites']=['As duas finais simuladas projetam 16 e 20 de dezembro enquanto falta a programação oficial.',
                    'Os mandos publicados de 2026 prevalecem quando o confronto histórico se repete. Futuras edições repetem a janela e o formato da revisão de agosto até novo regulamento.',
                    'A vaga de Sudamericana exige o campeão na elite do ano seguinte. O leitor de janeiro fornece os finalistas à Ordem 3.',
                    'Igualdade integral no último lugar de um grupo aguarda partida de desempate.',
                    'A abertura e a interface no jogo dependem de teste autorizado.']
    p=candidata/'Conferencia/ordem2/copa-colombia.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path);p.add_argument('--banco',action='store_true')
    a=p.parse_args();orig=a.anterior.resolve(strict=True);dst=a.saida.resolve()
    if a.banco:print(montar(orig,dst))
    else:compor(orig,dst)
