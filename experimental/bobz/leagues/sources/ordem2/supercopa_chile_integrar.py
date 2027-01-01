"""Instala a Supercopa de quatro clubes e a decisão de título da elite chilena."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, validate
from caliente_integrar import DIR, ZIG
from caliente_publicar import conferir, gravar
from pacena import empacotar

CAMPO=(2545,2191,2707,5980)
SUPER=613
DESEMPATE=1091


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'supercopa_chile_runtime.h',saida/'supercopa_chile_runtime.h')
    for nome,a,b in (
        ('brasil_regional.h','#include "copa_chile_nacional_runtime.h"',
         '#include "copa_chile_nacional_runtime.h"\n#include "supercopa_chile_runtime.h"'),
        ('brasil_regional.h','  chcup_tick(year,day);','  chcup_tick(year,day);\n  chsc_tick(year,day);'),
        ('brasil_engine.h','{{68,3140,4164,5188,68,68},{5459,5459}}',
         '{{68,3140,4164,5188,68,68},{5459,5459},{613,613},{1091}}'),
        ('brasil_engine.h','{{50,51,51,51,52,54},{52,54}}','{{50,51,51,51,52,54},{52,54},{52,54},{54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+1 && ch3_ativo()) return CH3_KO;',
         '  if (cp==BR_LOCAL_CP+1 && ch3_ativo()) return CH3_KO;\n'
         '  if (cp==BR_LOCAL_CP+2 && chsc_ativa()) return CHSC;\n'
         '  if (cp==BR_LOCAL_CP+3 && ch1_ativo()) return CH1_DESEMPATE;'),
        ('brasil_engine.h','  if (reg==CH3_KO && ch3_ativo()) return BR_LOCAL_CP+1;',
         '  if (reg==CH3_KO && ch3_ativo()) return BR_LOCAL_CP+1;\n'
         '  if (reg==CHSC && chsc_ativa()) return BR_LOCAL_CP+2;\n'
         '  if (reg==CH1_DESEMPATE && ch1_ativo()) return BR_LOCAL_CP+3;'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP || cp==BR_LOCAL_CP+1) {',
         '  if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+3) {\n    static const unsigned paginas[]={6,2,2,1};'),
        ('brasil_engine.h','i<(local?2:6) && n<max','i<(int)paginas[local] && n<max'),
        ('fl26swiss.c','static int chcup_ativo(void);',
         'static int ch1_ativo(void);\nstatic uint32_t ch1_campeao(int ano);\nstatic int chsc_ativa(void);\nstatic int chcup_ativo(void);'),
        ('fl26swiss.c','  if (reg==68 && chcup_ativo()) return chcup_campeao(orc_cal_year());',
         '  if (reg==68 && chcup_ativo()) return chcup_campeao(orc_cal_year());\n'
         '  if (reg==67 && ch1_ativo()) return ch1_campeao(orc_cal_year());'),
        ('fl26swiss.c','  if (chcup_proprio((uint16_t)reg) && reg!=chcup_registrando) return 0;',
         '  if (chcup_proprio((uint16_t)reg) && reg!=chcup_registrando) return 0;\n'
         '  if ((reg==CHSC && chsc_ativa()) || (reg==CH1_DESEMPATE && ch1_ativo())) return 0;'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode('utf8').splitlines()
    g,=[i for i,l in enumerate(ls) if l.startswith('gsuper 613 ')]
    ls[g]='lphase 613 613 2'
    d,=[i for i,l in enumerate(ls) if l.startswith('dates 613 ')]
    check(ls[d]=='dates 613 like=97 days=30','Datas anteriores da Supercopa divergentes')
    ls[d]='dates 613 like=97 days=19,20,24'
    ls.extend(('lpname 613 Semifinal y final','lphase 67 1091 2','lpname 1091 Definición del título'))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(ls)+sep).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco)
    dest.mkdir(parents=True)
    r=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    e=index(db/'CompetitionEntry.bin','CompetitionEntry')
    check(DESEMPATE not in r and cid(r[67],8,2320)==23 and cid(r[SUPER],8,2320)==511,
          'Família de regulamentos divergente')
    title=bytearray(r[1744]);title[8],title[2320]=23,0
    title[:8]=struct.pack('<4H',0,DESEMPATE,0,0)
    title[20:135]='Definición del título'.encode().ljust(115,b'\0')
    r[DESEMPATE]=bytes(title)
    sc=bytearray(r[SUPER]);sc[11]=(sc[11]&192)|4;r[SUPER]=bytes(sc)
    orig=sorted((row for row in e.values() if cid(row,8,11)==511),key=lambda row:row[9])
    check(len(orig)==2 and [row[9] for row in orig]==[1,2],'Inscrições anteriores divergentes')
    chave=max(e)
    for i,t in enumerate(CAMPO,1):
        row=bytearray(orig[i-1] if i<=2 else orig[0]);row[9]=i
        num=struct.unpack_from('<I',row,4)[0] if i<=2 else chave+i-2
        struct.pack_into('<II',row,0,t,num);e[num]=bytes(row)
    dados={'CompetitionRegulation.bin':r,'CompetitionEntry.bin':e}
    for p in db.glob('*.bin'):
        massa=dados.get(p.name)
        if massa:(dest/p.name).write_bytes(empacotar(p,[massa[k] for k in sorted(massa)]))
        else:shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)
    return {'cid':511,'rid':SUPER,'decisao_elite':DESEMPATE,'clubes_2026':CAMPO,
            'resultados_2026':[[2545,2191,2,4],[2707,5980,3,2],[2707,2191,0,0,8,7]],
            'fontes':['https://www.campeonatochileno.cl/noticias/todo-listo-para-la-supercopa-2026/',
                      'https://www.campeonatochileno.cl/ligas/supercopa/',
                      'https://www.anfp.cl/?jet_download=0eb34046ea45a8d6098a924f1e05556c7351fb83',
                      'https://www.campeonatochileno.cl/noticias/la-fecha-29-pone-en-juego-los-cupos-internacionales-y-la-permanencia/',
                      'https://www.campeonatochileno.cl/noticias/coquimbo-unido-el-primer-campeon-de-la-copa-de-la-liga-marathon/']}


def publicar(candidata,palco,fontes,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    base=candidata/'SiderAddons';mundo=base/'livecpk/_FL26Brasil'
    receitas=(base/'modules/fl26world.txt',mundo/'fl26world.txt')
    orig=receitas[0].read_bytes();rec=(palco/'fl26world.txt').read_bytes()
    check(receitas[1].read_bytes()==orig and receita(orig)==rec,'Receita divergente')
    validate(mundo,palco)
    rel=json.loads((palco/'supercopa-chile.json').read_bytes())
    nome='fl26brasil.dll';dll=(base/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
    check(all(p.read_bytes()==(anterior/nome).read_bytes() for p in dll),'Composição anterior divergente')
    rel['validacao']=conferir(fontes/nome,rec)
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_supercopa_chile.py',fontes],
                         text=True,capture_output=True,encoding='utf8',check=True)
    rel['replay']=teste.stdout.splitlines()
    dados=dict.fromkeys(receitas,rec)
    dados.update(dict.fromkeys(dll,(fontes/nome).read_bytes()))
    for nome in ('CompetitionRegulation.bin','CompetitionEntry.bin'):
        dados[table_dir(mundo)/nome]=(table_dir(palco)/nome).read_bytes()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    rel['limites']=['Os mandos da abertura de 2027, em 20, 21 e 25 de janeiro, repetem a janela anterior como projeção.',
                    'O cruzamento futuro usa vice da liga contra representante da Copa Chile e campeão contra representante da Copa de la Liga.',
                    'Uma duplicidade exclusiva entre as duas copas dá preferência à Copa Chile. A ANFP ainda não publicou esse caso.',
                    'Sede, neutralidade, pênaltis e interface em jogo aguardam autorização e verificação.']
    p=candidata/'Conferencia/ordem2/supercopa-chile.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true')
    a=p.parse_args();anterior=a.anterior.resolve(strict=True);saida=a.saida.resolve()
    if a.banco:
        rel=montar(anterior,saida)
        (saida/'supercopa-chile.json').write_text(json.dumps(rel,indent=2,ensure_ascii=False)+'\n','utf8')
        print(rel)
    else:compor(anterior,saida)
