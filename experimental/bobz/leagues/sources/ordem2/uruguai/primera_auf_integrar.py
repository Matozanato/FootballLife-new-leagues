"""Compõe Apertura, Intermedio/Inicial, Clausura e decisões no CID 234."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from primera_auf import DIR, EDICAO, apurar_2026, intermedio_uruguai, tabela
from abertura import PROJECT, check, index, table_dir, validate
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar
from pacena import empacotar

CID = 234
GRUPO, FINAL = 1251, 2275
INICIAL_2027 = (
    ((0, 5), (1, 4), (2, 3), (6, 7)),
    ((7, 2), (3, 1), (4, 0), (5, 6)),
    ((5, 7), (6, 4), (0, 3), (1, 2)),
    ((7, 1), (2, 0), (3, 6), (4, 5)),
    ((4, 7), (5, 3), (6, 2), (0, 1)),
    ((7, 0), (1, 6), (2, 5), (3, 4)),
    ((3, 7), (2, 4), (1, 5), (0, 6)),
)


def rodada(jogos, r):
    return min(dia(j[1]) for j in jogos if j[0] == r)


def vetor(v):
    return '{'+','.join(map(str, v))+'}'


def cabecalho():
    jogos = EDICAO['jogos']
    anual = [t[0] for t in EDICAO['tabela_anual']]
    pontos = [t[1] for t in EDICAO['tabela_anual']]
    anterior = [EDICAO['pontos_2025'].get(str(i),0) for i in anual]
    abertura = [t[0] for t in tabela(jogos['apertura'])]
    a, b = intermedio_uruguai(abertura, abertura[0])
    campo = a+b
    grade = sorted((r, campo.index(h), campo.index(v)) for chave in ('intermedio_a', 'intermedio_b')
                   for r, _, h, v, *_ in jogos[chave])
    # Mantém a janela aprovada e intercala uma rodada no meio de cada turno.
    a = [84, 91, 98, 105, 112, 119, 126, 133, 137, 140, 147, 154, 161, 175, 182]
    c = [217, 224, 231, 238, 245, 252, 259, 266, 270, 273, 280, 287, 294, 301, 308]
    return ('static const unsigned ur1_anual_2026[16]='+vetor(anual)+';\n'
            'static const unsigned ur1_pontos_2026[16]='+vetor(pontos)+';\n'
            'static const unsigned ur1_pontos_2025[16]='+vetor(anterior)+';\n'
            'static const unsigned ur1_promocao_2027[4]={73591,73590,73589,73593};\n'
            'static const unsigned ur1_dias_main[30]='+vetor(a+c)+';\n'
            'static const uint32_t ur1_intermedio_grade[56][3]={'+','.join(vetor(v) for v in grade)+'};\n')


def cabecalho_inicial():
    grade = [(r, a + grupo, b + grupo) for r, pares in enumerate(INICIAL_2027, 1)
             for grupo in (0, 8) for a, b in pares]
    return ('#define UR1_GRADE_INICIAL_2027 1\n'
            'static const uint32_t ur1_inicial_grade[56][3]={'+','.join(vetor(v) for v in grade)+'};\n')


def atualizar_inicial(anterior, saida):
    check('ur1_inicial_grade' not in (anterior/'primera_auf_2026.h').read_text('utf8'),
          'Grade de 2027 já presente na fonte')
    shutil.copytree(anterior, saida, ignore=shutil.ignore_patterns('*.dll', '*.lib', '*.o'))
    shutil.copy2(DIR/'primera_auf_runtime.h', saida)
    dados = saida/'primera_auf_2026.h'
    with dados.open('a', encoding='utf8') as arq:
        arq.write(cabecalho_inicial())
    subprocess.run([ZIG, 'cc', '-shared', '-target', 'x86_64-windows-gnu', '-O2', '-s', '-o',
                    'fl26brasil.dll', 'fl26swiss.c', '-lkernel32'], cwd=saida, check=True)


def compor(anterior, saida):
    shutil.copytree(anterior, saida, ignore=shutil.ignore_patterns('*.dll', '*.lib', '*.o'))
    for nome in ('primera_auf_runtime.h','primera_auf_menu.h'):
        shutil.copy2(DIR/nome, saida)
    (saida/'primera_auf_2026.h').write_text(cabecalho()+cabecalho_inicial(), 'utf8')
    for nome, antes, depois in (
        ('brasil_regional.h', '#include "copa_auf_runtime.h"',
         '#include "primera_auf_runtime.h"\n#include "copa_auf_runtime.h"'),
        ('brasil_regional.h', '  aucup_tick(year,day);', '  ur1_tick(year,day);\n  aucup_tick(year,day);'),
        ('brasil_grid.h', 'value==1568 ||', 'value==1568 || value==1251 ||'),
        ('brasil_engine.h', '#define BR_SHAPE_MAX 8', '#define BR_SHAPE_MAX 16'),
        ('brasil_engine.h','{2592,3616,544,544,544,544,544}}','{2592,3616,544,544,544,544,544},{2275,2275,2275}}'),
        ('brasil_engine.h','{50,50,50,51,52,53,54}}','{50,50,50,51,52,53,54},{50,51,52}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+9 && aucup_ativa()) return AUCUP;',
         '  if (cp==BR_LOCAL_CP+9 && aucup_ativa()) return AUCUP;\n'
         '  if (cp==BR_LOCAL_CP+10 && ur1_ativa()) return UR1_FINAL;'),
        ('brasil_engine.h','  if (reg==AUCUP && aucup_ativa()) return BR_LOCAL_CP+9;',
         '  if (reg==AUCUP && aucup_ativa()) return BR_LOCAL_CP+9;\n'
         '  if (reg==UR1_FINAL && ur1_ativa()) return BR_LOCAL_CP+10;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+9)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+10)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7};','paginas[]={6,2,2,1,5,5,7,4,1,7,3};'),
        ('fl26swiss.c', 'rounds[j].day = c->day[rounds[j].round];',
         'rounds[j].day = ur1_dia(id,orc_cal_year(),rounds[j].round,c->day[rounds[j].round]);'),
        ('fl26swiss.c', '(date_t){cal->day[round], round, FL26_DATE_KIND_LEAGUE};',
         '(date_t){ur1_dia(cal->reg,orc_cal_year(),round,cal->day[round]), round, FL26_DATE_KIND_LEAGUE};'),
        ('fl26swiss.c', '  if (aucup_propria((uint16_t)reg) && reg!=aucup_registrando) return 0;',
         '  if (aucup_propria((uint16_t)reg) && reg!=aucup_registrando) return 0;\n'
         '  if (ur1_ativa() && (reg==UR1_FINAL || (reg==UR1_GROUP && reg!=ur1_registrando))) return 0;'),
        ('fl26swiss.c', '#include "copa_auf_menu.h"',
         '#include "primera_auf_menu.h"\n#include "copa_auf_menu.h"'),
        ('fl26swiss.c', '  if (cfg==&aucup_menu) return aucup_menu_tabelas();',
         '  if (cfg==&aucup_menu) return aucup_menu_tabelas();\n  if (cfg==&ur1_menu) return ur1_menu_tabelas();'),
        ('fl26swiss.c','  if (trfa_field(comp)) return &trfa_menu;',
         '  if (trfa_field(comp)) return &trfa_menu;\n'
         '  if (comp==234 && ur1_ativa() && br_reg_matches(UR1_GROUP,orc_cal_year(),NULL)) return &ur1_menu;'),
    ):
        p = saida/nome
        src = p.read_text('utf8')
        check(src.count(antes)==1, 'Ponto de composição divergente '+antes)
        p.write_text(src.replace(antes, depois), 'utf8')
    subprocess.run([ZIG, 'cc', '-shared', '-target', 'x86_64-windows-gnu', '-O2', '-s', '-o',
                    'fl26brasil.dll', 'fl26swiss.c', '-lkernel32'], cwd=saida, check=True)


def receita(raw):
    linhas = raw.decode().splitlines()
    i, = [i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    f, = [i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    r, = [i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_rshape ')]
    linhas[r] += ' 1251 2026 16 1'
    jogos = EDICAO['jogos']
    grade = [227, 16|0x300, 30, 240]
    for rid, ps in ((227, jogos['apertura']+[[j[0]+15, *j[1:]] for j in jogos['clausura']]),
                    (GRUPO, jogos['intermedio_a']+jogos['intermedio_b'])):
        n = max(j[0] for j in ps)
        datas = [rodada(ps, r) for r in range(1, n+1)]
        check(all(a<b for a,b in zip(datas,datas[1:])), 'Rodadas fora de ordem')
        linhas[i] += ' '+' '.join(map(str, (rid,n,*datas)))
        for r,data,a,b,*_ in ps:
            if rid==227:
                grade.extend((r,a,b))
            if dia(data)!=datas[r-1]:
                linhas[f] += f' {rid} {a} {b} {datas[r-1]} {dia(data)}'
    linhas.extend(('xline fl26_swiss_brgrid '+' '.join(map(str,grade)),
                   f'lphase 227 {GRUPO} 5', f'lphase 227 {FINAL} 2',
                   f'lpname {GRUPO} Torneo Intermedio / Inicial', f'lpname {FINAL} Definiciones'))
    nl = '\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(linhas)+nl).encode()


def montar(mundo, palco):
    db=table_dir(mundo)
    destino=table_dir(palco)
    destino.mkdir(parents=True)
    arquivo=db/'CompetitionRegulation.bin'
    regs=index(arquivo,'CompetitionRegulation')
    check(not {GRUPO,FINAL}&regs.keys(), 'Faixa da Liga AUF ocupada')
    for rid,modelo,nome,n in ((GRUPO,227,'Torneo Intermedio / Inicial',16),(FINAL,1091,'Definiciones',2)):
        row=bytearray(regs[modelo]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8
        row[11]=(row[11]&192)|n
        row[20:135]=nome.encode().ljust(115,b'\0')
        regs[rid]=bytes(row)
    for p in db.glob('*.bin'):
        if p==arquivo:
            (destino/p.name).write_bytes(empacotar(p,[regs[i] for i in sorted(regs)]))
        else:
            shutil.copy2(p,destino/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)
    rel={'cid':CID,'rids':[227,GRUPO,FINAL],'historico':apurar_2026(),'fontes':EDICAO['fontes']}
    (palco/'primera-auf.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')


def publicar(candidata, palco, fonte, anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    receitas=(sider/'modules/fl26world.txt',mundo/'fl26world.txt')
    raw=receitas[0].read_bytes()
    novo=(palco/'fl26world.txt').read_bytes()
    check(receitas[1].read_bytes()==raw and receita(raw)==novo,'Receita de publicação divergente')
    validate(mundo,palco)
    nome='fl26brasil.dll'
    dlls=(sider/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
    check(all(p.read_bytes()==(anterior/nome).read_bytes() for p in dlls),'Composição anterior divergente')
    rel=json.loads((palco/'primera-auf.json').read_bytes())
    rel['controles']=conferir(fonte/nome,novo)
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_primera_auf.py',fonte],
                         text=True,encoding='utf8',check=True,capture_output=True)
    rel['replay']=teste.stdout.splitlines()
    rel['limites']=['Janelas de 2027 projetadas conforme a aprovação do Inicial e das três fases.',
                    'O estádio neutro, o desempate de liderança e a virada A–B aguardam integração complementar.',
                    'A terceira vaga da abertura segue provisória até a volta de Atenas–Colón.',
                    'A semifinal e as duas finais de 2026 têm resultados de bancada.']
    dados=dict.fromkeys(receitas,novo)
    dados.update(dict.fromkeys(dlls,(fonte/nome).read_bytes()))
    db='CompetitionRegulation.bin'
    dados[table_dir(mundo)/db]=(table_dir(palco)/db).read_bytes()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    p=candidata/'Conferencia/ordem2/primera-auf.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true')
    p.add_argument('--inicial-2027',action='store_true')
    p.add_argument('--publicar',nargs=2,type=Path,metavar=('FONTE','ANTERIOR'))
    args=p.parse_args()
    if args.publicar:
        print(publicar(args.anterior.resolve(strict=True),args.saida.resolve(strict=True),*args.publicar))
    elif args.inicial_2027:
        atualizar_inicial(args.anterior,args.saida)
    else:
        montar(args.anterior,args.saida) if args.banco else compor(args.anterior,args.saida)
