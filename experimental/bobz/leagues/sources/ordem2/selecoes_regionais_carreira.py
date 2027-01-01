"""Prepara a edição de referência OFI no motor de carreira e reproduz a edição em bancada C."""
import argparse
from collections import defaultdict
from datetime import date, timedelta
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from abertura import PROJECT, check
from ofi_selecoes_2026 import conferir
from selecoes_regionais_integrar import DIR, ZIG, dia, trocar

CALENDARIO_2027 = 'https://ofi.com.uy/news/images/circulares/2824_Calendario_de_Competencias_OFI_2027.pdf'
INSCRICOES_2027 = ('https://www.ofi.org.uy/news/images/circulares/'
                  '2831_23_Copa_Nal._de_Selecciones_Absoluta_y_Sub_18-Llamado_a_Inscripci%C3%B3n.pdf')


def dados_ofi(conf):
    mapa, series, mata = (json.loads((conf/n).read_bytes()) for n in (
        'selecoes-regionais.json', 'ofi-fase-series-2026.json', 'ofi-eliminatorias-2026.json'))
    ids = mapa['competitions']['ofi']['teams']
    fases = defaultdict(list)
    final = conferir(series, mata, lambda c, f, ida, volta: fases[c, f].append((ida, volta)))
    check(len(fases) == 13 and len(ids) == 35, 'Campo OFI incompleto')
    return ids, series['grupos'], fases, final


def datas_grupo(g):
    datas = defaultdict(list)
    for j in g['jogos']:
        datas[j['rodada']].append(j['dia'])
    dias = [min(v) for _, v in sorted(datas.items())]
    check(list(sorted(set(dias))) == dias and list(sorted(datas)) == list(range(1, len(dias)+1)),
          'As datas-base da OFI não seguem as rodadas')
    return dias


def dia_grupo_2027(rid, dia_2026):
    # O Norte tinha aberto uma semana antes das demais confederações em 2026.
    if rid == 63065:
        return dia_2026 + (5 if dia_2026 > 9 else 6)
    return dia_2026-1


def datas_duelo_2027(conf, fase, ida, volta):
    if conf == 'nacional':
        return ida-8, volta-8
    if fase == 'final':
        return ida-1, min(volta-1, 62)
    if conf == 'litoral-norte':
        return ida+2, volta+2
    return ida-1, volta-1


def abertura_2027(conf):
    _, grupos, fases, _ = dados_ofi(conf)

    def data(d):
        return (date(2027,1,1)+timedelta(days=d)).isoformat()

    regionais = [{'confederacao':g['confederacao'], 'serie':g['serie'], 'rid':g['rid'],
                  'campo_projetado':g['setores'],
                  'jogos_projetados': [{'data':data(dia_grupo_2027(g['rid'],j['dia'])), 'mandante':j['mandante'],
                                        'visitante':j['visitante']} for j in g['jogos']]} for g in grupos]
    janela = []
    for (c, f), duelos in fases.items():
        datas = [datas_duelo_2027(c,f,dia(a['data']),dia(b['data'])) for a,b in duelos]
        janela.append({'confederacao':c, 'fase':f, 'datas_projetadas':[[data(a),data(b)] for a,b in datas],
                       'vagas':len(duelos)*2})
    check(min(j['data'] for g in regionais for j in g['jogos_projetados']) == '2027-01-16' and
          min(x[0] for p in janela if p['confederacao']=='nacional' for x in p['datas_projetadas']) == '2027-03-06' and
          max(x[1] for p in janela if p['confederacao']!='nacional' for x in p['datas_projetadas']) <= '2027-03-04',
          'A projeção não preservou as duas aberturas federativas')
    return {'edicao':2027, 'regulamento_usado':2026, 'calendario_oficial':CALENDARIO_2027,
            'circular_inscricoes':INSCRICOES_2027,
            'listas':{'corte':'2027-01-12','hora_local':'15:00','limite_comet':40,
                      'adicoes_comet':5,'data_limite_adicoes':'2027-03-04','hora_local_adicoes':'15:00',
                      'elenco_nativo_projetado':18,'habilitacao_oficial':'Art. 429 e registro no COMET'},
            'regional':{'inicio':'2027-01-16','series_projetadas':regionais},
            'nacional':{'inicio':'2027-03-06','classificados_das_confederacoes':8},
            'mata_mata':janela,
            'projecao':'Grupos, participantes, mandos, calendário de detalhe e regras esportivas copiadas de 2026. '
                      'A fase nacional usa as vagas da carreira. A convocação nativa usa os vínculos no corte; '
                      'habilitações e adições oficiais dependem do COMET.'}


def dados_c(ids, grupos, fases):
    def vetor(xs):
        return '{'+','.join(map(str, xs))+'}'

    linhas = ['#define SRO_INICIO '+str(min(j['dia'] for g in grupos for j in g['jogos'])),
              '#define SRO_CORTE_2027 11', '#define SRO_INICIO_2027 15',
              'static const uint32_t sro_ids[SRO_TIMES]='+vetor(sorted(ids.values()))+';',
              'static const sro_grupo sro_grupos[SRO_GRUPOS]={']
    ordem = [(c, s) for c, ss in (('sur', 'ABC'), ('litoral-norte', ['única']), ('litoral', 'AB'),
                                   ('este', 'ABC')) for s in ss]
    for c, s in ordem:
        g, = [g for g in grupos if (c, s) == (g['confederacao'], g['serie'])]
        campo = [ids[x] for x in g['setores']]
        datas = [dia_grupo_2027(g['rid'],d) for d in datas_grupo(g)]
        linhas.append('  '+vetor([g['rid'], len(campo), len(g['jogos']), len(datas), vetor(campo),vetor(datas)])+',')
    linhas.extend(('};', 'static const sro_ajuste sro_ajustes_2027[]={'))
    for g in grupos:
        r, dias = g['rid'], datas_grupo(g)
        for j in g['jogos']:
            base = dias[j['rodada']-1]
            if base != j['dia']:
                linhas.append('  '+vetor((r,j['tid_mandante'],j['tid_visitante'],
                    dia_grupo_2027(r,base),dia_grupo_2027(r,j['dia'])))+',')
    linhas.extend(('};', 'static const sro_fase sro_fases[SRO_FASES]={'))
    tipos = [*range(33, 43), 51, 52, 54]
    for k, ((conf, fase), duelos) in zip(tipos, fases.items(), strict=True):
        pares = []
        for a,b in duelos:
            ida, volta = dia(a['data']), dia(b['data'])
            pares.append(vetor((ids[a['mandante']],ids[a['visitante']],ida,volta,
                                *datas_duelo_2027(conf,fase,ida,volta))))
        final = fase == 'final'
        linhas.append('  '+vetor([k, len(pares), int(final), int(final and conf == 'sur'), vetor(pares)])+',')
    return '\n'.join([*linhas, '};', ''])


def compor_fonte(origem, fonte, conf):
    ids, grupos, fases, _ = dados_ofi(conf)
    shutil.copytree(origem, fonte, ignore=shutil.ignore_patterns('*.dll', '*.lib', '*.o', '*.exe', '*.pdb'))
    for nome in ('selecoes_regionais_ofi.h', 'selecoes_regionais_ofi_motor.h', 'selecoes_regionais_runtime.h'):
        shutil.copy2(DIR/nome, fonte/nome)
    (fonte/'selecoes_regionais_ofi_dados.h').write_text(dados_c(ids, grupos, fases), 'utf8')
    integrado = '#include "selecoes_regionais_ofi.h"' in (fonte/'brasil_engine.h').read_text('utf8')
    anterior = (
            ('brasil_engine.h', '#include "selecoes_regionais_runtime.h"',
             '#include "selecoes_regionais_runtime.h"\n#include "selecoes_regionais_ofi.h"'),
            ('brasil_engine.h', '  sr_tick();',
             '  sr_tick();\n  if (sro_ativo) {\n    void* sr_bloco=orc_blk();\n'
             '    if (sr_bloco) sro_tick(sr_bloco,orc_cal_year(),today());\n  }'),
            ('fl26swiss.c', '  if (caliente_proprio((uint16_t)reg) && reg!=caliente_registrando) return 0;',
             '  if (sro_proprio((uint16_t)reg) && reg!=sro_registrando) return 0;\n'
             '  if (caliente_proprio((uint16_t)reg) && reg!=caliente_registrando) return 0;'),
            ('brasil_engine.h', 'static int br_cp_reg(int cp)\n{',
             '#define SRO_CP (BR_LOCAL_CP+34)\nstatic int br_cp_reg(int cp)\n{\n'
             '  if (cp==SRO_CP && sro_ativo) return SRO_RID;'),
            ('brasil_engine.h', 'static int br_cp_of(uint16_t reg)\n{',
             'static int br_cp_of(uint16_t reg)\n{\n  if (reg==SRO_RID && sro_ativo) return SRO_CP;'),
            ('brasil_engine.h', '  if (r0 == 0xffff) return 0;',
             '  if (r0 == 0xffff) return 0;\n  if (cp==SRO_CP) return sro_paginas(reg,kind,round,max);'),
            ('fl26swiss.c', '      unsigned width=pool?pool->count:0;\n      uint16_t rid=g_lph[i].reg;',
             '      uint16_t rid=g_lph[i].reg;\n      unsigned width=pool?pool->count:sro_largura(rid);'),
            ('fl26swiss.c', '#define BR_LEAGUE_CALENDARS 304', '#define BR_LEAGUE_CALENDARS 320'),
            ('fl26swiss.c', 'enum { BR_FIXTURE_MAX = 5504 };', 'enum { BR_FIXTURE_MAX = 5632 };'),
    )
    calendario_novo = (
        ('fl26swiss.c', 'rounds[j].day = ec27_dia(id,orc_cal_year(),rounds[j].round,ur1_dia(id,orc_cal_year(),rounds[j].round,c->day[rounds[j].round]));',
         'rounds[j].day = sro_dia_rodada(id,orc_cal_year(),rounds[j].round,ec27_dia(id,orc_cal_year(),rounds[j].round,ur1_dia(id,orc_cal_year(),rounds[j].round,c->day[rounds[j].round])));'),
        ('fl26swiss.c', '(date_t){ec27_dia(cal->reg,orc_cal_year(),round,ur1_dia(cal->reg,orc_cal_year(),round,cal->day[round])), round, FL26_DATE_KIND_LEAGUE}',
         '(date_t){sro_dia_rodada(cal->reg,orc_cal_year(),round,ec27_dia(cal->reg,orc_cal_year(),round,ur1_dia(cal->reg,orc_cal_year(),round,cal->day[round]))), round, FL26_DATE_KIND_LEAGUE}'),
        ('fl26swiss.c', '        day = br_group_fixture_day(block, reg, year, (int)day, (uint32_t)id, home, away);',
         '        day = sro_dia_partida(reg,year,home,away,(unsigned)day);\n'
         '        day = br_group_fixture_day(block, reg, year, (int)day, (uint32_t)id, home, away);'),
    )
    for nome, antes, depois in (*(() if integrado else anterior), *calendario_novo):
        p = fonte/nome
        p.write_text(trocar(p.read_text('utf8'), antes, depois), 'utf8')
    if not integrado:
        integrar_motor(fonte/'copa_peru_lambayeque_motor.h')
    subprocess.run([ZIG, 'cc', '-shared', '-target', 'x86_64-windows-gnu', '-O2', '-s', '-o',
                    'fl26brasil.dll', 'fl26swiss.c', '-lkernel32'], cwd=fonte, check=True)


def integrar_motor(p):
    s = p.read_text('utf8')
    ajustes = (
        ('static const unsigned char* pe_lamb_ida_no_registro(',
         '#include "selecoes_regionais_ofi_motor.h"\n\nstatic const unsigned char* pe_lamb_ida_no_registro('),
        ('static int pe_lamb_fim_da_volta(void* processo)\n{',
         'static int pe_lamb_fim_da_volta(void* processo)\n{\n'
         '  int ofi=sro_fim_humano(processo,0);\n  if (ofi>=0) return ofi;'),
        ('static uint8_t pe_lamb_ia_decidida(void* processo, unsigned char* volta)\n{',
         'static uint8_t pe_lamb_ia_decidida(void* processo, unsigned char* volta)\n{\n'
         '  int ofi=pe_lamb_motor_ativo?sro_ia_resultado(volta,orc_cal_year()):-1;\n'
         '  if (ofi>=0) return (uint8_t)ofi;'),
        ('static uint8_t pe_lamb_penaltis(uint16_t id)\n{',
         'static uint8_t pe_lamb_penaltis(uint16_t id)\n{\n  if (sro_opcao(id)) return 1;'),
        ('static uint8_t pe_lamb_prorrogacao(uint16_t id)\n{',
         'static uint8_t pe_lamb_prorrogacao(uint16_t id)\n{\n'
         '  const sro_fase* ofi=sro_opcao(id);\n  if (ofi) return ofi->final;'),
        ('} pe_lamb_ganchos[]={',
         '} pe_lamb_ganchos[]={\n'
         '  {0x449909u,0x4499d0u,sro_fim_prorrogacao,{0xe8,0xc2,0x00,0x00,0x00,0x8b,0xd0,0xeb,0x18}},\n'
         '  {0x1332b14u,0x151c240u,sro_ia_gols_fora,{0xe8,0x27,0x97,0x1e,0x00,0x3c,0x01,0x75,0x0d}},\n'
         '  {0x1332b2du,PE_LAMB_PK_RVA,pe_lamb_penaltis,{0xe8,0x4e,0xaa,0x1e,0x00,0x84,0xc0,0x75,0x0d}},'),
        ('  int configurado=0;', '  int configurado=sro_ativo;'),
    )
    for a, b in ajustes:
        s = trocar(s, a, b)
    p.write_text(s, 'utf8')


def receita_ofi(raw, conf):
    _, grupos, _, _ = dados_ofi(conf)
    sep = '\r\n' if b'\r\n' in raw else '\n'
    linhas = raw.decode('utf8').splitlines()
    ativacao = 'xline fl26_swiss_sr_ofi '
    anterior = [i for i,l in enumerate(linhas) if l.startswith(ativacao)]
    if anterior:
        check(len(anterior)==1 and linhas[anterior[0]]==ativacao+'2026','A abertura OFI já foi alterada')
        linhas[anterior[0]] = ativacao+'2026 2027'
    else:
        linhas = integrar_receita_2026(linhas, grupos)
        linhas.append(ativacao+'2026 2027')
    campo = [l.replace('fieldblock 878 2026 ', 'fieldblock 878 2027 ',1)
             for l in linhas if l.startswith('fieldblock 878 2026 ')]
    check(len(campo)==9 and not set(campo)&set(linhas),'Campo projetado OFI 2027 divergente')
    linhas.extend(campo)
    return (sep.join(linhas)+sep).encode()


def integrar_receita_2026(linhas, grupos):
    d, = [i for i, l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    f, = [i for i, l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for g in grupos:
        dias = datas_grupo(g)
        rid, n = g['rid'], len(g['setores'])
        flags = 256 | (512 if g['turnos'] == 2 else 0) | (1024 if n % 2 else 0)
        grade = [rid, n | flags, len(dias), len(g['jogos'])]
        for j in g['jogos']:
            r, a, b = j['rodada'], j['tid_mandante'], j['tid_visitante']
            grade.extend((r, a, b))
            if dias[r-1] != j['dia']:
                linhas[f] += ' ' + ' '.join(map(str, (rid, a, b, dias[r-1], j['dia'])))
        linhas[d] += ' ' + ' '.join(map(str, (rid, len(dias), *dias)))
        linhas.append('xline fl26_swiss_brgrid '+' '.join(map(str, grade)))
    lpn = 'lpname 64093 Fase Nacional'
    check(linhas.count(lpn) == 1, 'A legenda da OFI não corresponde à composição')
    linhas[linhas.index(lpn)] = 'lpname 64093 Eliminatorias de Confederaciones y Fase Nacional'
    return linhas


def leitor_ofi(raw):
    if b'    fl26_swiss_sr_ofi = true,' in raw:
        return raw
    sep = b'\r\n' if b'\r\n' in raw else b'\n'
    ancora = b'local swiss_exports = {'+sep
    return trocar(raw, ancora, ancora+b'    fl26_swiss_sr_ofi = true,'+sep)


def testar_carreira_ofi(conf, fonte):
    ids, grupos, fases, final = dados_ofi(conf)
    dados = []
    for ano in (2026,2027):
        for g in grupos:
            bases = datas_grupo(g)
            for j in g['jogos']:
                data = j['dia'] if ano==2026 else dia_grupo_2027(g['rid'],j['dia'])
                dados.extend((g['rid'], data, j['tid_mandante'], j['tid_visitante'], *j['placar'],
                              j['rodada']-1,bases[j['rodada']-1]))
        for (c,f), duelos in fases.items():
            for a, b in duelos:
                ida, volta = a['placar'], b['regulamentar'] or b['placar']
                extra = [v-r for v, r in zip(b['placar'], volta)]
                penaltis = b['penaltis'] or (0,0)
                datas = dia(a['data']), dia(b['data'])
                if ano==2027:
                    datas = datas_duelo_2027(c,f,*datas)
                    if (c,f)==('nacional','final'):
                        ida,volta,extra,penaltis = (2,0),(0,1),(0,0),(0,0)
                        vencedores_2027 = a['mandante'],a['visitante']
                dados.extend((ids[a['mandante']],ids[a['visitante']],*datas,*ida,*volta,*extra,*penaltis))
        dados.extend(ids[n] for n in (final['nacional'] if ano==2026 else vencedores_2027))
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz') as temp:
        b = Path(temp)
        (b/'selecoes_regionais_ofi_dados.h').write_text(dados_c(ids, grupos, fases), 'utf8')
        motor = (fonte/'brasil_engine.h').read_text('utf8')
        segmentos = [('static int br_round_legs(', 'static int br_round_complete('),
                     ('static int br_make_kind_dates(', 'static int br_make_kind('),
                     ('static void br_new_edition(', '/* the reg\'s list:'),
                     ('/* rows[]: the clubs to rank;', 'static int br_better(')]
        (b/'oficina_agenda.h').write_text(''.join(motor[motor.index(a):motor.index(c, motor.index(a))]
                                                 for a, c in segmentos), 'utf8')
        ranking = (fonte/'ofi_b_runtime.h').read_text('utf8')
        (b/'oficina_ranking.h').write_text(ranking[ranking.index('static int ofib_merito('):
                                                  ranking.index('static int ofib_mata_ordem(')], 'utf8')
        motor = (fonte/'selecoes_regionais_ofi_motor.h').read_text('utf8')
        for endereco, funcao in {'0x443e30u': 'prolongar', '0xa3e8a0u': 'leitor_placar',
                                 '0x8c9df0u': 'ler_gols'}.items():
            motor = trocar(motor, endereco, '(uintptr_t)'+funcao)
        (b/'oficina_motor.h').write_text(motor, 'utf8')
        exe = b/'carreira-ofi.exe'
        for nome in ('selecoes_regionais_runtime.h','selecoes_regionais_ofi.h'):
            shutil.copy2(fonte/nome,b)
        teste = shutil.copy2(DIR/'test_ofi_selecoes_carreira.c',b)
        subprocess.run([ZIG, 'cc', '-O2', '-UNDEBUG', '-I', b, '-I', fonte.resolve(), teste, '-o', exe],
                       check=True, cwd=b)
        subprocess.run([exe], input=' '.join(map(str, dados)), encoding='utf8', check=True, cwd=b)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata', type=Path)
    p.add_argument('origem', type=Path)
    p.add_argument('fonte', type=Path)
    p.add_argument('palco', type=Path)
    a = p.parse_args()
    conf = a.candidata/'Conferencia/ordem2'
    compor_fonte(a.origem, a.fonte, conf)
    a.palco.mkdir()
    modules = a.candidata/'SiderAddons/modules'
    (a.palco/'fl26world.txt').write_bytes(receita_ofi((modules/'fl26world.txt').read_bytes(), conf))
    (a.palco/'brasil_config.lua').write_bytes(leitor_ofi((modules/'brasil_config.lua').read_bytes()))
    (a.palco/'ofi-abertura-2027.json').write_text(json.dumps(abertura_2027(conf),ensure_ascii=False,indent=2)+'\n','utf8')
    testar_carreira_ofi(conf, a.fonte)
