"""Integra o Torneo BetPlay e a troca de clubes com a elite pelo promedio."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, validate
from caliente_integrar import DIR, ZIG, dia
from caliente_publicar import conferir, gravar
from colombia_ascenso import EDICAO, LIGAS, apurar
from pacena import empacotar

RIDS=(1364,2388,3412)


def partes():
    for k in ('B1','B2'):
        reg=[r[0] for r in LIGAS[k]['tabela']]
        fase=EDICAO[k]
        times=[t for g in fase['grupos'] for t,*_ in g['tabela']]
        jogos=sorted(j for g in fase['grupos'] for j in g['jogos'])
        yield reg,times,jogos,fase['final']


def cabecalho():
    def vetor(xs):return '{'+','.join(map(str,xs))+'}'
    def arr(xs):return vetor(vetor(x) for x in xs)
    base=list(partes())
    out=['static const uint8_t cotorneo_seeds[2][8]='+arr([r.index(i) for i in t] for r,t,_,_ in base)+';',
         'static const uint8_t cotorneo_grade_base[2][24][3]='+vetor(
            arr((j,t.index(a),t.index(b)) for j,_,a,b,*_ in jogos) for _,t,jogos,_ in base)+';',
         'static const uint16_t cotorneo_janelas[2][2]='+arr([dia(jogos[0][1]),dia(f[0][0])] for _,_,jogos,f in base)+';',
         'static const uint16_t cotorneo_finais[2][2]='+arr([dia(j[0]) for j in f] for *_,f in base)+';',
         'static const uint32_t cotorneo_historico[20][3]='+arr(
            (i,(v[2]<<7)|v[3],(v[0]<<7)|v[1]) for i,v in EDICAO['promedio'].items())+';']
    return '\n'.join((*out,''))


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    for nome in ('colombia_ascenso_runtime.h','colombia_ascenso_menu.h'):
        shutil.copy2(DIR/nome,saida/nome)
    (saida/'colombia_ascenso_2026.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "copa_colombia_runtime.h"','#include "copa_colombia_runtime.h"\n#include "colombia_ascenso_runtime.h"'),
        ('brasil_regional.h','  betcup_tick(year,day);','  cotorneo_tick(year,day);\n  betcup_tick(year,day);'),
        ('betplay.h','games, head;','games, head, wins;'),
        ('betplay.h','row->games++;row->points','row->games++;row->wins+=gf>ga;row->points'),
        ('copa_colombia_runtime.h','static int betcup_ligas(int ano,co_row_t a[20],co_row_t b[16])\n{\n  if (!co_regular(COL_I,ano,a)) return 0;',
         'static int cotorneo_regular(int ano,unsigned fase,co_row_t b[16])\n{'),
        ('copa_colombia_runtime.h','    if (d<0 || d>=150) continue;',
         '    if (d<0 || (d>=150)!=(fase!=0)) continue;'),
        ('copa_colombia_runtime.h','static void betcup_campo(',
         'static int betcup_ligas(int ano,co_row_t a[20],co_row_t b[16])\n{\n'
         '  return co_regular(COL_I,ano,a) && cotorneo_regular(ano,0,b);\n}\n\nstatic void betcup_campo('),
        ('copa_colombia_runtime.h','    if (r!=COL_QF && (r!=BETCUP_B || !m[6] || rec_day(orc_blk(),*(const uint16_t*)m)>=182)) continue;',
         '    if (r!=COL_QF && r!=1364 && !(r==3412 && m[6]==50)) continue;'),
        ('brasil_grid.h','value==1150','value==1364 || value==2388 || value==1150'),
        ('brasil_engine.h','{2174,2174,3198,4222,126,126,126}}','{2174,2174,3198,4222,126,126,126},{3412,3412,3412,3412}}'),
        ('brasil_engine.h','{50,51,50,50,51,52,54}}','{50,51,50,50,51,52,54},{50,51,52,54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+6 && betcup_ativa()) return BETCUP;',
         '  if (cp==BR_LOCAL_CP+6 && betcup_ativa()) return BETCUP;\n'
         '  if (cp==BR_LOCAL_CP+7 && cotorneo_ativo()) return COTORNEO_KO;'),
        ('brasil_engine.h','  if (reg==BETCUP && betcup_ativa()) return BR_LOCAL_CP+6;',
         '  if (reg==BETCUP && betcup_ativa()) return BR_LOCAL_CP+6;\n'
         '  if (reg==COTORNEO_KO && cotorneo_ativo()) return BR_LOCAL_CP+7;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+6)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+7)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7};','paginas[]={6,2,2,1,5,5,7,4};'),
        ('fl26swiss.c','  if (betcup_proprio((uint16_t)reg) && reg!=betcup_registrando) return 0;',
         '  if (betcup_proprio((uint16_t)reg) && reg!=betcup_registrando) return 0;\n'
         '  if (cotorneo_proprio((uint16_t)reg) && reg!=cotorneo_registrando) return 0;'),
        ('fl26swiss.c','#include "copa_colombia_menu.h"','#include "copa_colombia_menu.h"\n#include "colombia_ascenso_menu.h"\nstatic uint16_t g_lph_std;'),
        ('fl26swiss.c','  if (cfg==&betcup_menu) return betcup_tabelas();',
         '  if (cfg==&betcup_menu) return betcup_tabelas();\n'
         '  if (cfg==cotorneo_menu || cfg==cotorneo_menu+1) return cotorneo_tabelas((unsigned)(cfg-cotorneo_menu));'),
        ('fl26swiss.c','  if (trfa_field(comp)) return &trfa_menu;',
         '  if (trfa_field(comp)) return &trfa_menu;\n'
         '  if (comp==226 && cotorneo_ativo() && (g_lph_std==COTORNEO_I || g_lph_std==COTORNEO_II))\n'
         '    return cotorneo_menu+(g_lph_std==COTORNEO_II);'),
        ('fl26swiss.c','      if (caliente_proprio(rid) && rid!=CALIENTE_CUP) width=17;',
         '      if (caliente_proprio(rid) && rid!=CALIENTE_CUP) width=17;\n'
         '      if (cotorneo_proprio(rid) && rid!=COTORNEO_KO) width=8;'),
    ):
        p=saida/nome;s=p.read_text('utf8');check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def compor_join(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'colombia_ascenso_join.h',saida/'colombia_ascenso_join.h')
    p=saida/'fl26join.c';s=p.read_text('utf8')
    for a,b in (
        ('static int simon_moved;','static int simon_moved, colombia_moved;'),
        ('  if (simon_moved && (id==223','  if (colombia_moved && (id==119 || id==168 || id==169 || id==340)) return 1;\n'
         '  if (simon_moved && (id==223'),
        ('static void cal_exchange(const uint16_t* closed, int nclosed)\n{',
         '#include "colombia_ascenso_join.h"\n\nstatic void cal_exchange(const uint16_t* closed, int nclosed)\n{'),
        ('    int metro=p->up==335 && p->low==56320 && p->n==2;', '''    if (p->up==168 && p->low==340) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*col_reader)(int,uint32_t*,int);
      col_reader ler=layer?(col_reader)(void*)GetProcAddress(layer,"fl26_swiss_col_virada"):NULL;
      if (ler && ler(calendar_closing_year(game_date())-1,NULL,0)>=0) continue;
    }
    int metro=p->up==335 && p->low==56320 && p->n==2;'''),
        ('  g_rg_all = 0; g_rg_nall = 0;\n#else\n  if (nalone && g_ncpair)',
         '  g_rg_all = 0; g_rg_nall = 0;\n  if (newyear) colombia_exchange();\n#else\n  if (nalone && g_ncpair)'),
    ):
        check(s.count(a)==1,'Ponto da virada colombiana divergente '+a)
        s=s.replace(a,b)
    check(s.count('simon_moved=0;')==2,'Virada colombiana sem reinício de ano')
    p.write_text(s.replace('simon_moved=0;','simon_moved=0;colombia_moved=0;'),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26join.dll',
                    'fl26join.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    j,=[j for j,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for rid,(_,_,jogos,_) in zip(RIDS[:2],partes(),strict=True):
        dias={r:min(dia(d) for rd,d,*_ in jogos if rd==r) for r in range(1,7)}
        ls[i]+=' '+' '.join(map(str,(rid,6,*dias.values())))
        for r,d,a,b,*_ in jogos:
            if dia(d)!=dias[r]:ls[j]+=' '+' '.join(map(str,(rid,a,b,dias[r],dia(d))))
    for prefixo in ('xline fl26_swiss_rshape ','jline fl26_join_rshape '):
        idx,=[idx for idx,l in enumerate(ls) if l.startswith(prefixo)]
        check(len(ls[idx].split()[2:])<=24,'Sem vagas para os formatos')
        ls[idx]+=' 1364 2026 8 2 2388 2026 8 2'
    ls.extend(('lphase 340 1364 5','lphase 340 2388 5','lphase 340 3412 2',
               'lpname 1364 Cuadrangulares del Apertura','lpname 2388 Cuadrangulares del Clausura','lpname 3412 Finales y ascenso'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    r=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    check(cid(r[340],8,2320)==226 and not set(RIDS)&r.keys(),'Faixa de regulamentos ocupada')
    for rid,tipo,n,nome in zip(RIDS,(4,4,3),(8,8,2),('Cuadrangulares I','Cuadrangulares II','Finales y ascenso'),strict=True):
        row=bytearray(r[340 if tipo==4 else 2174]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=226,0;row[11]=(row[11]&192)|n
        row[20:135]=nome.encode().ljust(115,b'\0')
        r[rid]=bytes(row)
    for p in db.glob('*.bin'):
        if p.name=='CompetitionRegulation.bin':(dest/p.name).write_bytes(empacotar(p,[r[i] for i in sorted(r)]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)
    rel={'cid':226,'rids':RIDS,'quindio':apurar(),'boca':apurar((0,3)),'fontes':EDICAO['fontes']}
    (palco/'colombia-ascenso.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel


def publicar(candidata,palco,fontes,anterior,join,join_anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    sider=candidata/'SiderAddons';mundo=sider/'livecpk/_FL26Brasil'
    receitas=(sider/'modules/fl26world.txt',mundo/'fl26world.txt')
    orig=receitas[0].read_bytes();rec=(palco/'fl26world.txt').read_bytes()
    check(orig==receitas[1].read_bytes() and receita(orig)==rec,'Receita de publicação divergente')
    validate(mundo,palco)
    dados=dict.fromkeys(receitas,rec)
    for nome,ant,novo in (('fl26brasil.dll',anterior,fontes),('fl26join.dll',join_anterior,join)):
        destinos=(sider/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
        before=(ant/nome).read_bytes()
        check(all(p.read_bytes()==before for p in destinos),'Composição anterior divergente '+nome)
        dados.update(dict.fromkeys(destinos,(novo/nome).read_bytes()))
    nome='CompetitionRegulation.bin'
    dados[table_dir(mundo)/nome]=(table_dir(palco)/nome).read_bytes()
    rel=json.loads((palco/'colombia-ascenso.json').read_bytes())
    rel['validacao']=conferir(fontes/'fl26brasil.dll',rec)
    for teste in ('test_colombia_ascenso.py','test_copa_colombia.py'):
        resultado=subprocess.run([sys.executable,'-X','utf8','-B',DIR/teste,fontes],
                                 text=True,capture_output=True,encoding='utf8',check=True)
        rel[teste]=resultado.stdout.splitlines()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    rel['limites']=['A volta da final da B e as séries de acesso estão em disputa. Os placares de cenário não são gravados na candidata.',
                    'As datas das séries de acesso repetem a janela projetada de dezembro enquanto falta a programação.',
                    'O último empate integral na fronteira de descenso interrompe a virada até a definição prevista no regulamento.',
                    'O histórico do promedio avança com o save. Uma carreira sem o histórico anterior precisa reconstituí-lo.',
                    'O callback de fechamento e as telas de grupo em jogo dependem de teste autorizado.']
    destino=candidata/'Conferencia/ordem2/colombia-ascenso.json'
    dados[destino]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true');p.add_argument('--join',action='store_true')
    a=p.parse_args();orig=a.anterior.resolve(strict=True);dst=a.saida.resolve()
    if a.banco:print(montar(orig,dst))
    elif a.join:compor_join(orig,dst)
    else:compor(orig,dst)
