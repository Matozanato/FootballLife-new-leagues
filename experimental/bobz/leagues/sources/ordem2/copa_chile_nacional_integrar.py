"""Compõe a Copa Chile no CID original, com duas zonas e mata-mata da ANFP."""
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
from copa_chile_nacional import EDICAO, OITAVAS, apurar
from pacena import empacotar
from test_campos_seriados import testar as testar_campos

CID=56
CHAVE=68
GRUPOS=(1092,2116)
QUARTAS=(3140,4164,5188)


def campos():
    return [[t for g in letras for t in EDICAO['grupos'][g]] for letras in ('ABCD','EFGH')]


def cabecalho():
    def nums(a):return '{'+','.join(map(str,a))+'}'
    a=apurar();times=[c for zona in campos() for c in zona]
    ref={str(c):EDICAO['ranking_bases'].get(str(c),50+i) for i,c in enumerate(times)}
    for menor,maior in EDICAO['mandos_comprovados']:
        check(ref[str(menor)]>ref[str(maior)],'Ranking de mandos divergente')
    # Em confrontos sem ranking publicado, a carreira usa o sorteio previsto para empate.
    ranking=[EDICAO['ranking_bases'].get(str(c),65535) for c in times]
    linhas=['static const uint32_t chcup_sementes[32]='+nums(times)+';',
            'static const uint16_t chcup_ranking[32]='+nums(ranking)+';',
            'static const uint8_t chcup_grade_2026[2][48][3]={']
    for i,letras in enumerate(('ABCD','EFGH')):
        c=times[16*i:16*(i+1)]
        jogos=sorted((r,c.index(x),c.index(y)) for g in letras for r,_,x,y,*_ in EDICAO['jogos'][g])
        linhas.append('  '+nums(nums(j) for j in jogos)+',')
    linhas.append('};')
    s=[f'{g}{j}' for g in 'ABCDEFGH' for j in (1,2)]
    linhas.append('static const uint8_t chcup_oitavas[16]='+nums(s.index(x) for p in OITAVAS for x in p.split())+';')
    def datas(f):return nums(nums(dia(j[0]) for j in v) for v in f)
    linhas.append('static const uint16_t chcup_datas_oitavas[8][2]='+datas(a['oitavas'])+';')
    linhas.append('static const uint16_t chcup_datas_quartas[3][4]={'+','.join(nums(
        dia(j[0]) for v in a['quartas'][i:i+n] for j in v) for i,n in ((0,1),(1,1),(2,2)))+'};')
    linhas.append('static const uint16_t chcup_datas_semis[2][2]='+datas(a['semis'])+';')
    linhas.append('static const uint16_t chcup_datas_final[1][2]={{'+str(dia(EDICAO['final_projetada']))+',0}};')
    return '\n'.join((*linhas,''))


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    for sufixo in ('runtime.h','menu.h'):
        nome='copa_chile_nacional_'+sufixo
        shutil.copy2(DIR/nome,saida/nome)
    (saida/'copa_chile_nacional_2026.h').write_text(cabecalho(),'utf8')
    macros='''#define BR_LOCAL_CP (CP_BR_BASE+6+BRREG_MAX)
static const uint16_t br_chile_pg[][6]={{68,3140,4164,5188,68,68},{5459,5459}};
static const uint8_t br_chile_kind[][6]={{50,51,51,51,52,54},{52,54}};
'''
    for nome,a,b in (
        ('brasil_regional.h','#include "chile_segunda_runtime.h"',
         '#include "chile_segunda_runtime.h"\n#include "copa_chile_nacional_runtime.h"'),
        ('brasil_regional.h','  ch3_tick(year,day);','  ch3_tick(year,day);\n  chcup_tick(year,day);'),
        ('brasil_grid.h','value==1363','value==1092 || value==2116 || value==1363'),
        ('brasil_engine.h','static int br_cp_reg(int cp)\n{',
         macros+'static int br_cp_reg(int cp)\n{\n'
         '  if (cp==BR_LOCAL_CP && chcup_ativo()) return 68;\n'
         '  if (cp==BR_LOCAL_CP+1 && ch3_ativo()) return CH3_KO;'),
        ('brasil_engine.h','  int year = orc_cal_year(), first = -1;',
         '  if (reg==68 && chcup_ativo()) return BR_LOCAL_CP;\n'
         '  if (reg==CH3_KO && ch3_ativo()) return BR_LOCAL_CP+1;\n'
         '  int year = orc_cal_year(), first = -1;'),
        ('brasil_engine.h','  uint8_t ks[3 * BRCUP_PHASES], rs[3 * BRCUP_PHASES]; int nk = 0;',
         '''  if (cp==BR_LOCAL_CP || cp==BR_LOCAL_CP+1) {
    unsigned local=cp-BR_LOCAL_CP;
    for (int i=0;i<(local?2:6) && n<max;i++) {
      uint16_t rid=br_chile_pg[local][i];uint8_t k=br_chile_kind[local][i];
      unsigned char* r=ko_round(rid,k);
      if (!ko_slots(r)) continue;
      const unsigned char* m=ko_match(*(const uint16_t*)(ko_slot(r,0)+2));
      if (!m || *(const uint16_t*)(m+4)!=rid || *(const uint16_t*)(m+8)!=orc_cal_year()) continue;
      reg[n]=rid;kind[n]=k;round[n++]=(uint8_t)i;
    }
    return n;
  }
  uint8_t ks[3 * BRCUP_PHASES], rs[3 * BRCUP_PHASES]; int nk = 0;'''),
        ('fl26swiss.c','static int ch3_ativo(void);',
         'static int chcup_ativo(void);\nstatic uint32_t chcup_campeao(int ano);\nstatic int ch3_ativo(void);'),
        ('fl26swiss.c','  if (reg==339 && ch3_ativo()) return ch3_campeao(orc_cal_year());',
         '  if (reg==339 && ch3_ativo()) return ch3_campeao(orc_cal_year());\n'
         '  if (reg==68 && chcup_ativo()) return chcup_campeao(orc_cal_year());'),
        ('fl26swiss.c','  if (ch3_proprio((uint16_t)reg) && reg!=ch3_registrando) return 0;',
         '  if (ch3_proprio((uint16_t)reg) && reg!=ch3_registrando) return 0;\n'
         '  if (chcup_proprio((uint16_t)reg) && reg!=chcup_registrando) return 0;'),
        ('fl26swiss.c','#include "copa_peru_menu.h"','#include "copa_peru_menu.h"\n#include "copa_chile_nacional_menu.h"'),
        ('fl26swiss.c','  if (trfa_field(comp)) return &trfa_menu;',
         '  if (trfa_field(comp)) return &trfa_menu;\n'
         '  if (comp==CHCUP_CID && chcup_ativo() && br_reg_matches(chcup_grupos[0],orc_cal_year(),NULL)) return &chcup_menu;'),
        ('fl26swiss.c','  if (cfg==&trfa_menu) return trfa_tables();',
         '  if (cfg==&trfa_menu) return trfa_tables();\n  if (cfg==&chcup_menu) return chcup_ve_tabelas();'),
        ('fl26swiss.c','      it.en = phase && pool && rec_count(phase) == pool->count &&',
         '''      unsigned width=pool?pool->count:0;
      uint16_t rid=g_lph[i].reg;
      if (ch3_proprio(rid) && rid!=CH3_BASE && rid!=CH3_KO) width=7;
      if (caliente_proprio(rid) && rid!=CALIENTE_CUP) width=17;
      if (liga3_proprio(rid) && rid>=62976 && rid<=62983) width=rid<62980?liga3_larguras[rid-62976]:4;
      it.en = phase && width && rec_count(phase) == width &&'''),
        ('fl26swiss.c','if ((reg==541 && apf_copa_banco_ativo()) || (reg==543 && caliente_ativo())) return winner_now(reg);',
         'if ((reg==541 && apf_copa_banco_ativo()) || (reg==543 && caliente_ativo()) ||\n'
         '      (reg==68 && chcup_ativo())) return winner_now(reg);'),
    ):
        p=saida/nome
        s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw,cortes):
    ls=raw.decode('utf8').splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('league 338 ')]
    check(' cup=68 ' in ls[i] and ' cupall=1 ' in ls[i],'Origem legada da Copa Chile divergente')
    ls[i]=ls[i].replace(' cupall=1 ',' ')
    i,=[i for i,l in enumerate(ls) if l.startswith('jline fl26_join_chain_fields ')]
    fila=ls[i].split();fila.remove('68');ls[i]=' '.join(fila)
    calendario,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    partidas,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for fase,rid in zip(('ABCD','EFGH'),GRUPOS,strict=True):
        jogos=[p for g in fase for p in EDICAO['jogos'][g]]
        dias={r:min(dia(p[1]) for p in jogos if p[0]==r) for r in range(1,7)}
        ls[calendario]+=' '+' '.join(map(str,(rid,6,*dias.values())))
        for r,d,a,b,*_ in jogos:
            if dias[r]!=dia(d):ls[partidas]+=' '+' '.join(map(str,(rid,a,b,dias[r],dia(d))))
    ls.extend('fieldblock '+' '.join(map(str,b)) for b in cortes)
    ls.extend(('lphase 68 68 2','lpname 68 Eliminatorias'))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(ls)+sep).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco)
    dest.mkdir(parents=True)
    regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    ens=index(db/'CompetitionEntry.bin','CompetitionEntry')
    times=[t for zona in campos() for t in zona]
    profissionais={struct.unpack_from('<I',r)[0] for r in ens.values() if cid(r,8,11) in (23,224)}
    check(set(times)==profissionais and len(times)==32,'Inscritos divergem da Primera e Ascenso')
    check(cid(regs[CHAVE],8,2320)==CID and not set((*GRUPOS,*QUARTAS))&regs.keys(),'RIDs ocupados ou CID divergente')
    for rid,nome,n in zip((*GRUPOS,*QUARTAS),('Zona Norte','Zona Sur','Cuartos I','Cuartos II','Cuartos III y IV'),
                          (16,16,2,2,4),strict=True):
        row=bytearray(regs[338 if rid in GRUPOS else CHAVE]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|n
        row[20:135]=nome.encode().ljust(115,b'\0')
        regs[rid]=bytes(row)
    orig=sorted((r for r in ens.values() if cid(r,8,11)==CID),key=lambda r:r[9])
    check(len(orig)==16 and [r[9] for r in orig]==list(range(1,17)),'Campo anterior da Copa Chile divergente')
    chave=max(ens)
    for i,t in enumerate(times,1):
        num=struct.unpack_from('<I',orig[i-1],4)[0] if i<=16 else chave+i-16
        row=bytearray(orig[i-1] if i<=16 else orig[0]);row[9]=i
        struct.pack_into('<II',row,0,t,num);ens[num]=bytes(row)
    dados={'CompetitionRegulation.bin':regs,'CompetitionEntry.bin':ens}
    for p in db.glob('*.bin'):
        massa=dados.get(p.name)
        if massa:(dest/p.name).write_bytes(empacotar(p,[massa[k] for k in sorted(massa)]))
        else:shutil.copy2(p,dest/p.name)
    cortes=[(CID,2026,rid,1+16*i,16,32) for i,rid in enumerate(GRUPOS)]
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes(),cortes))
    validate(mundo,palco)
    rel={'cid':CID,'blocos':cortes,'rids':(CHAVE,*GRUPOS,*QUARTAS),'historico':apurar(),'fontes':EDICAO['fontes']}
    (palco/'copa-chile.json').write_text(json.dumps(rel,indent=2,ensure_ascii=False)+'\n','utf8')
    return rel


def publicar(candidata,palco,fontes,anterior,join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    base=candidata/'SiderAddons';mundo=base/'livecpk/_FL26Brasil'
    receitas=(base/'modules/fl26world.txt',mundo/'fl26world.txt')
    orig=receitas[0].read_bytes();rec=(palco/'fl26world.txt').read_bytes()
    rel=json.loads((palco/'copa-chile.json').read_bytes())
    check(receitas[1].read_bytes()==orig and receita(orig,rel['blocos'])==rec,'Receita divergente')
    validate(mundo,palco)
    modulo='fl26brasil.dll'
    dll=(base/'modules'/modulo,candidata/'FL26 Mod Studio/pack/modules'/modulo)
    check(all(p.read_bytes()==(anterior/modulo).read_bytes() for p in dll),'Composição anterior divergente')
    check((base/'modules/fl26join.dll').read_bytes()==(join/'fl26join.dll').read_bytes(),'Inscrição anterior divergente')
    confirmados=testar_campos(join,palco,rel['blocos'],base/'modules/brasil_config.lua')
    check([v[6:] for v in confirmados]==campos(),'A leitura do BIN mudou a ordem geográfica')
    rel['validacao']=conferir(fontes/modulo,rec)
    resultado=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_copa_chile_nacional.py',fontes],
                             text=True,capture_output=True,encoding='utf8',check=True)
    rel['replay']=resultado.stdout.splitlines()
    dados=dict.fromkeys(receitas,rec)
    dados.update(dict.fromkeys(dll,(fontes/modulo).read_bytes()))
    for nome in ('CompetitionRegulation.bin','CompetitionEntry.bin'):
        dados[table_dir(mundo)/nome]=(table_dir(palco)/nome).read_bytes()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    rel['limites']=['A matriz de 2026 serve de referência para o calendário e o sorteio de 2027.',
                    'Vagas sem ranking publicado usam sorteio nas eliminatórias. Empate integral por vaga de grupo aguarda disciplina.',
                    'A data de 13 de dezembro e a sede da final aguardam confirmação pela ANFP.',
                    'Estádio neutro e pênaltis no fluxo do jogo aguardam ensaio autorizado.',
                    'A Supercopa e a vaga Chile 4 dependem dos respectivos vínculos anuais.']
    p=candidata/'Conferencia/ordem2/copa-chile.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true')
    a=p.parse_args()
    if a.banco:print(montar(a.anterior.resolve(strict=True),a.saida.resolve()))
    else:compor(a.anterior.resolve(strict=True),a.saida.resolve())
