"""Concilia a virada argentina de 2026 com os campos físicos da candidata."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from capacidade import PROJECT, check
from federal_a_fases import abertura, eliminatorias
from interior_2027 import FEDERAL, projetar
from inventario import inventario
from liga_profesional import EDICAO as LPF, descensos, tabela
from primera_c_clubes import EDICAO as C, IDS
from primera_nacional import EDICAO as NACIONAL, replay

DIR = Path(__file__).resolve().parents[1]
B_METRO = (DIR.parent / 'conmebol')
FONTES = {
    'nacional': 'https://www.afa.com.ar/es/posts/agenda-para-las-proximas-jornadas-de-primera-nacional-primera-b-y-primera-c',
    'nacional_resultados_27_11': NACIONAL['fontes']['resultados_27_11'],
    'excursionistas': 'https://www.afa.com.ar/es/posts/excursionistas-se-consagro-campeon-de-la-primera-b',
    'primeira_b': 'https://assets1.afa.com.ar/2026/Lau/Boletin-Especial-6824---Reglamento-del-Campeonato-de-Primera-Division-B-2026.pdf',
    'primeira_c': C['regulamento'],
    'lujan': C['acesso_certo_afa'],
    'federal': 'https://assets1.afa.com.ar/2026/BOLETINES/14-REGLAMENTO-FEDERAL-A-2026-14.04.26.pdf',
    'interior': 'https://afacffa.com.ar/novedades-del-encuentro-de-dirigentes-los-principales-anuncios-para-el-futbol-del-interior/',
    'regional': 'https://ascensodelinterior.com.ar/noticias/36633/el-reglamento-oficial-del-torneo-regional-2026/',
    'promocoes_2027': 'https://deportv.gob.ar/futbol/vuelven-promociones-futbol-ascenso-nid%3A18214',
}
COMPETICOES = {'liga_profesional': (22,), 'nacional': (218, 219), 'primera_b': (220,),
               'federal_a': (821, 822, 823, 824), 'interior': (845,), 'primera_c': (830,), 'regional': (825,)}


def mova(origens, movimentos):
    result = {torneio: set(clubes) for torneio, clubes in origens.items()}
    ids = [clube for clubes in origens.values() for clube in clubes]
    check(len(set(ids)) == len(ids), 'Um clube aparece em duas origens do sistema de ligas')
    movimentados = set()
    for origem, destino, clubes in movimentos:
        for clube in clubes:
            check(clube in origens[origem] and clube not in movimentados,
                  f'Origem divergente ou troca repetida para {clube}')
            result[origem].remove(clube)
            result[destino].add(clube)
            movimentados.add(clube)
    check(sum(map(len, result.values())) == len(ids), 'A virada perdeu ou duplicou clubes')
    return result


def conferir(candidata, banco):
    ed = json.loads((B_METRO / 'argentina2026.json').read_bytes())
    mapa = json.loads((B_METRO / 'argentina_gigapack_ids.json').read_bytes())
    b = {mapa[c['nl']][0]['id'] for c in ed['primera_b']['clubes']}
    campo_federal = abertura()
    reg = json.loads((banco / 'regional.json').read_bytes())
    origens = {
        'liga_profesional': set(map(int, LPF['zonas'])),
        'nacional': {r[0] for grupo in NACIONAL['tabelas'] for r in grupo},
        'primera_b': b,
        'federal_a': {t for grupo in campo_federal['primeira'] for t in grupo},
        'interior': set(),
        'primera_c': {IDS[int(c)] for c in C['clubes']},
        'regional': {t for z in reg['zonas'] for t in z['inscritos']},
        'promocional': {IDS[1075]},
        'desfiliados': set(),
    }
    contagens = {nome: len(campo) for nome, campo in origens.items()}
    check(list(contagens.values()) == [30, 36, 22, 37, 0, 28, 245, 1, 0], 'Campos de 2026 divergentes')
    liga = tabela(LPF['apertura'] + LPF['clausura'], origens['liga_profesional'])
    caem_lpf = descensos(liga, LPF['promedio'])
    invent = inventario(candidata)
    leitura = {c['cid']: {r[1] for r in c['inscritos']} for c in invent['paises']['Argentina']}
    instalados = {k: set().union(*(leitura.get(c,()) for c in cids)) for k, cids in COMPETICOES.items()}
    cenarios = []
    for i, (b_vencedor, c_vencedor) in enumerate(((73363, IDS[253]), (73364, IDS[256]))):
        nacional = replay(i)
        federal = eliminatorias(campo_federal, (i, i))
        interior = projetar(banco, i)
        licencas_simuladas = [t for campo in interior['convidados_projetados'].values() for t in campo]
        quedas_federal = campo_federal['descensos']
        check(set(quedas_federal) == FEDERAL.keys(), 'A apuração do Federal alterou o campo do Interior')
        metro = [t for t in nacional['descensos'] if t in (73353, 73340, 73348)]
        indiretos = [t for t in nacional['descensos'] if t == 73355]
        check((len(metro), len(indiretos)) == (3, 1), 'Afiliados dos quatro clubes não conciliados')
        fa = [federal['primeiro_acesso'], federal['final_revalida'][i]]
        fluxo = [
            ('liga_profesional', 'nacional', caem_lpf), ('nacional', 'liga_profesional', nacional['acessos']),
            ('nacional', 'primera_b', metro), ('nacional', 'federal_a', indiretos),
            ('primera_b', 'nacional', [73379, b_vencedor]), ('federal_a', 'nacional', fa),
            ('primera_b', 'primera_c', [73368, 73383]), ('primera_c', 'primera_b', [IDS[290], c_vencedor]),
            ('primera_c', 'desfiliados', [IDS[346]]), ('promocional', 'primera_c', [IDS[1075]]),
            ('federal_a', 'interior', quedas_federal), ('regional', 'federal_a', interior['classificados_federal']),
            ('regional', 'interior', interior['classificados_interior']), ('regional', 'interior', licencas_simuladas),
        ]
        campos = mova(origens, fluxo)
        check(list(map(len, campos.values())) == [30, 36, 23, 36, 64, 28, 181, 0, 1],
              'Quantidades da virada divergentes')
        check(set().union(*map(set, interior['zonas_projetadas'])) == campos['interior'],
              'As quatro zonas do Interior precisam coincidir com os direitos e as licenças simuladas')
        cenarios.append({'movimentos': fluxo, 'campos': {k: sorted(v) for k, v in campos.items()},
                         'nacional_semifinais': nacional['fases'][-2]['chaves'],
                         'nacional_placares_simulados': nacional['resultados_simulados'],
                         'diferenca_banco': {k: {'faltantes': sorted(campos[k]-v), 'excedentes': sorted(v-campos[k])}
                                             for k,v in instalados.items()},
                         'zonas_projetadas_interior': interior['zonas_projetadas'],
                         'regioes_projetadas_interior': interior['regiao_por_clube']})
    mudam = [k for k in COMPETICOES if cenarios[0]['campos'][k] != cenarios[1]['campos'][k]]
    check(set(mudam) >= COMPETICOES.keys() - {'regional'},
          'Os desfechos precisam alterar os campos dos seis torneios de destino')
    try:
        mova(origens, [*fluxo, ('regional', 'interior', interior['classificados_federal'][:1])])
    except ValueError:
        pass
    else:
        raise ValueError('Uma classificação simultânea entrou em duas divisões')
    return {'fontes': FONTES, 'sha256_receita': invent['sha256_receita'], 'origens_2026': contagens,
            'nacional_resultados_27_11': [j[:5] for j in NACIONAL['reduzido'][1] if j[0]=='2026-11-27'],
            'fisicos_candidata': {k: len(v) for k, v in instalados.items()}, 'cenarios': cenarios,
            'campos_alterados_entre_cenarios': mudam,
            'hipoteses': ['Nacional calculada em 36 pelo fluxo de 2026. A imprensa pública informou duas zonas de 17, '
                          'largura ainda sujeita ao boletim de 2027.',
                          'Federal A calculado em 36, um a menos que o anúncio do Conselho de março.',
                          'Interior: 16 vagas esportivas, 48 licenças simuladas. Regional: 181 continuidades antes das novas vagas locais.',
                          'Sem publicação de inscrições ou sorteios.']}


def testar_movimentos(rel, banco):
    from caliente_integrar import ZIG

    ordem=('liga_profesional','nacional','primera_b','federal_a','interior','primera_c','regional',
           'promocional','desfiliados')
    with TemporaryDirectory(dir=banco.parent) as temp:
        exe=Path(temp)/'virada.exe'
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG',Path(__file__).with_name('test_virada_argentina.c'),'-o',exe],check=True)
        for c in rel['cenarios']:
            fim=c['campos'];ini={k:set(v) for k,v in fim.items()}
            for de,para,clubs in reversed(c['movimentos']):
                ini[para].difference_update(clubs);ini[de].update(clubs)
            assert {k:len(v) for k,v in ini.items()}==rel['origens_2026']
            campos=[x for conjunto in (ini,fim) for k in ordem for x in (len(conjunto[k]),*sorted(conjunto[k]))]
            direitos=[t for _,_,clubs in c['movimentos'] for t in clubs]
            subprocess.run([exe],input=' '.join(map(str,campos+direitos)),text=True,check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata', type=Path)
    p.add_argument('--saida', type=Path)
    p.add_argument('--prova-nativa', action='store_true')
    a = p.parse_args()
    banco = PROJECT / '.work/ordem2-raiz/regional/ensaio-02'
    rel = conferir(a.candidata.resolve(strict=True), banco)
    if a.prova_nativa:
        testar_movimentos(rel,banco)
    if a.saida:
        a.saida.write_text(json.dumps(rel, ensure_ascii=False, indent=2) + '\n', 'utf8')
    print('Argentina: dois cenários de 30/36/23/36/64/28, com 181 remanescentes do Regional e sem inscrições duplicadas.')
