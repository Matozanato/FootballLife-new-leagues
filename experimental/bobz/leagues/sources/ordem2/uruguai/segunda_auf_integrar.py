"""Liga o Torneo Competencia e as séries de acesso aos encaixes da Segunda AUF."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from segunda_auf import SEGUNDA, apurar_2026
from primera_auf_integrar import DIR, PROJECT, ZIG, check, conferir, dia, empacotar, gravar, index, rodada, table_dir, validate, vetor

CID=235
GRUPO,PLAY=1369,2393


def compor(anterior,saida,join=False):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    selecao=('primera_bc_join.h', '''  if (n<1 || n>2 || na<=n || nb<=n ||
      (n==2 && (cairam[0]==cairam[1] || subiram[0]==subiram[1]))) return 0;
  int ai[2]={-1,-1}, bi[2]={-1,-1};''',
             '''  if (n<1 || n>3 || na<=n || nb<=n) return 0;
  for (int i=0;i<n;i++) for (int j=0;j<i;j++)
    if (cairam[i]==cairam[j] || subiram[i]==subiram[j]) return 0;
  int ai[3]={-1,-1,-1}, bi[3]={-1,-1,-1};''')
    if join:
        trocas=(('fl26join.c','    int metro=p->up==335 && p->low==56320 && p->n==2;',
                 '    int uruguai=p->up==227 && p->low==345 && p->n==3;\n'
                 '    int metro=p->up==335 && p->low==56320 && p->n==2;'),
                ('fl26join.c','!metro && !peru && !chile','!uruguai && !metro && !peru && !chile'),
                ('fl26join.c','    } else if (metro || peru) {', '''    } else if (uruguai) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*ur_read)(int,uint32_t*,int);
      ur_read sobe=layer?(ur_read)(void*)GetProcAddress(layer,"fl26_swiss_ur2_acessos"):NULL;
      ur_read desce=layer?(ur_read)(void*)GetProcAddress(layer,"fl26_swiss_ur1_descensos"):NULL;
      uint32_t subiram[3],cairam[3];
      int ano=calendar_closing_year(game_date())-1;
      if (na!=16 || nb!=14 || !sobe || !desce || sobe(ano,subiram,3)!=3 || desce(ano,cairam,3)!=3) continue;
      r=cal_swap_selected(la,na,lb,nb,cairam,subiram,down,up,3);
    } else if (metro || peru) {'''))
    else:
        shutil.copy2(DIR.parent/'primera_bc_join.h',saida)
        shutil.copy2(DIR/'segunda_auf_runtime.h',saida)
        jogos=SEGUNDA['jogos']
        grupos=[sorted({t for j in jogos[k] for t in j[2:4]}) for k in ('competencia_a','competencia_b')]
        clubes=grupos[0]+grupos[1]
        grade=sorted((j[0],clubes.index(j[2]),clubes.index(j[3])) for k in ('competencia_a','competencia_b') for j in jogos[k])
        (saida/'segunda_auf_2026.h').write_text('static const unsigned ur2_clubes[14]='+vetor(clubes)+';\n'
             'static const unsigned ur2_comp_grade[42][3]={'+','.join(vetor(v) for v in grade)+'};\n','utf8')
        trocas=(
            ('brasil_regional.h','#include "primera_auf_runtime.h"','#include "primera_auf_runtime.h"\n#include "segunda_auf_runtime.h"'),
            ('brasil_regional.h','  ur1_tick(year,day);','  ur1_tick(year,day);\n  ur2_tick(year,day);'),
            ('brasil_grid.h','value==1251 ||','value==1251 || value==1369 ||'),
            ('brasil_regional.h','#include "medias_b.h"',
             'static int ur2_ativa(void);\nstatic int ur2_tabela(int ano,co_row_t* t);\n#include "medias_b.h"'),
            ('fl26swiss.c','  if (ur1_ativa() && (reg==UR1_FINAL || (reg==UR1_GROUP && reg!=ur1_registrando))) return 0;',
             '  if (ur1_ativa() && (reg==UR1_FINAL || (reg==UR1_GROUP && reg!=ur1_registrando))) return 0;\n'
             '  if (ur2_ativa() && (reg==UR2_PLAY || (reg==UR2_GROUP && reg!=ur2_registrando))) return 0;'),
            ('medias_b.h','    uint32_t capacity=0;', '''    if (ur2_ativa() && year>=2026) {
      co_row_t tabela[14];
      if (!ur2_tabela(year,tabela)) return 0;
      for (unsigned i=0;i<14;i++) {
        handles[i]=tabela[i].club;
        stats[i]=(auf_season_row_t){tabela[i].club>>14,tabela[i].points,tabela[i].games};
      }
      return 1;
    }
    uint32_t capacity=0;'''),
            ('brasil_engine.h','{2275,2275,2275}}','{2275,2275,2275},{2393,2393,2393}}'),
            ('brasil_engine.h','{50,51,52}}','{50,51,52},{50,51,52}}'),
            ('brasil_engine.h','  if (cp==BR_LOCAL_CP+10 && ur1_ativa()) return UR1_FINAL;',
             '  if (cp==BR_LOCAL_CP+10 && ur1_ativa()) return UR1_FINAL;\n'
             '  if (cp==BR_LOCAL_CP+11 && ur2_ativa()) return UR2_PLAY;'),
            ('brasil_engine.h','  if (reg==UR1_FINAL && ur1_ativa()) return BR_LOCAL_CP+10;',
             '  if (reg==UR1_FINAL && ur1_ativa()) return BR_LOCAL_CP+10;\n'
             '  if (reg==UR2_PLAY && ur2_ativa()) return BR_LOCAL_CP+11;'),
            ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+10)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+11)'),
            ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7,3};','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3};'),
        )
    for nome,antes,depois in (*trocas,selecao):
        p=saida/nome
        src=p.read_text('utf8')
        n=3 if join and antes=='!metro && !peru && !chile' else 1
        check(src.count(antes)==n,'Ponto de composição divergente '+antes)
        p.write_text(src.replace(antes,depois),'utf8')
    n='fl26join' if join else 'fl26brasil'
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',n+'.dll',
                    ('fl26join' if join else 'fl26swiss')+'.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    ca,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    fi,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_rshape ')]
    ls[i]+=' 1369 2026 14 1'
    j=SEGUNDA['jogos']
    grade=[345,14|0x300,26,182]
    for rid,v in ((345,j['regular']),(GRUPO,j['competencia_a']+j['competencia_b'])):
        n=max(r[0] for r in v)
        dias=[rodada(v,k) for k in range(1,n+1)]
        check(all(d<e for d,e in zip(dias,dias[1:])),'Datas fora de ordem')
        ls[ca]+=' '+' '.join(map(str,(rid,n,*dias)))
        for r,d,a,b,*_ in v:
            if rid==345:
                grade.extend((r,a,b))
            if dia(d)!=dias[r-1]:
                ls[fi]+=f' {rid} {a} {b} {dias[r-1]} {dia(d)}'
    ls.extend(('xline fl26_swiss_brgrid '+' '.join(map(str,grade)), f'lphase 345 {GRUPO} 1',
               f'lphase 345 {PLAY} 2',f'lpname {GRUPO} Torneo Competencia',f'lpname {PLAY} Finales y tercer ascenso'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    arq=db/'CompetitionRegulation.bin'
    regs=index(arq,'CompetitionRegulation')
    check(not {GRUPO,PLAY}&regs.keys(),'Faixa da Segunda AUF já ocupada')
    for rid,modelo,nome,n in ((GRUPO,345,'Torneo Competencia',14),(PLAY,1091,'Finales y tercer ascenso',4)):
        row=bytearray(regs[modelo]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|n
        row[20:135]=nome.encode().ljust(115,b'\0');regs[rid]=bytes(row)
    for p in db.glob('*.bin'):
        if p==arq:
            (dest/p.name).write_bytes(empacotar(p,[regs[i] for i in sorted(regs)]))
        else:
            shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def publicar(candidata,palco,fonte,anterior,join,join_anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata portátil de desenvolvimento')
    sider=candidata/'SiderAddons';mundo=sider/'livecpk/_FL26Brasil'
    receitas=(sider/'modules/fl26world.txt',mundo/'fl26world.txt')
    raw=receitas[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    check(receitas[1].read_bytes()==raw and receita(raw)==novo,'Receita de publicação divergente')
    validate(mundo,palco)
    dados=dict.fromkeys(receitas,novo)
    for nome,novo_ref,old_ref in (('fl26brasil.dll',fonte,anterior),('fl26join.dll',join,join_anterior)):
        dlls=(sider/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
        check(all(p.read_bytes()==(old_ref/nome).read_bytes() for p in dlls),'Composição anterior divergente '+nome)
        dados.update(dict.fromkeys(dlls,(novo_ref/nome).read_bytes()))
    tab='CompetitionRegulation.bin'
    dados[table_dir(mundo)/tab]=(table_dir(palco)/tab).read_bytes()
    rel={'cid':CID,'rids':[345,GRUPO,PLAY],'historico':apurar_2026(),'fontes':SEGUNDA['fontes'],
         'controles':conferir(fonte/'fl26brasil.dll',novo)}
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_segunda_auf.py',fonte,join],
                         text=True,encoding='utf8',capture_output=True,check=True)
    rel['replay']=teste.stdout.splitlines()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    p=candidata/'Conferencia/ordem2/segunda-auf.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true');p.add_argument('--join',action='store_true')
    p.add_argument('--publicar',nargs=4,type=Path)
    a=p.parse_args()
    if a.publicar:
        print(publicar(a.anterior.resolve(strict=True),a.saida.resolve(strict=True),*a.publicar))
    elif a.banco:
        montar(a.anterior,a.saida)
    else:
        compor(a.anterior,a.saida,a.join)
