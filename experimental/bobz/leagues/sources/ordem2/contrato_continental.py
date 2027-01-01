"""Inventaria as origens domésticas para o próximo integrador de vagas."""
import json
from pathlib import Path
import sys

from preservacao import digest


# Copa principal no catálogo físico. A aplicação esportiva de cada vaga depende da edição.
ORIGENS = {
    'Argentina': (30, 59),
    'Bolívia': (223, 538),
    'Brasil': (29, 31),
    'Chile': (67, 68, 24576),
    'Colômbia': (119, 126),
    'Equador': (224, 539, 64126),
    'Paraguai': (225, 541),
    'Peru': (226, 543),
    'Uruguai': (227, 544),
    'Venezuela': (228, 546),
}

# O tipo vem do produtor do resultado, pois o leitor de tabelas copia os valores brutos.
LEITORES = {
    59: ('fl26_swiss_copa_argentina_fechamento', 'Team ID', 'campeão e vice no ano seguinte'),
    67: ('fl26_swiss_ch1_fechamento', 'Team ID', 'quatro primeiros após a decisão de título'),
    68: ('fl26_swiss_chcup_fechamento', 'Team ID', 'campeão e vice'),
    119: ('fl26_swiss_col_liga_fechamento', 'Team ID', 'campeões dos semestres e 20 clubes da reclassificação'),
    126: ('fl26_swiss_betcup_fechamento', 'Team ID', 'campeão e vice no ano seguinte'),
    224: ('fl26_swiss_ec27_fechamento', 'Team ID', 'campeão, vice e 16 clubes da tabela no ano seguinte'),
    226: ('fl26_swiss_pe1_fechamento', 'Team ID', '18 clubes em ordem esportiva'),
    227: ('fl26_swiss_ur1_fechamento', 'Team ID', 'campeão, vice, dois finalistas do Inicial ou Intermedio e 16 clubes da anual'),
    539: ('fl26_swiss_copa_ecuador_fechamento', 'Team ID', 'quatro finalistas no ano seguinte'),
    544: ('fl26_swiss_aucup_fechamento', 'Team ID', 'campeão e vice no ano seguinte'),
    24576: ('fl26_swiss_kept_table', 'Team ID', 'campeão e vice'),
    64126: ('fl26_swiss_kept_table', 'Team ID', 'campeão e vice'),
}


def contrato(candidata, recibo):
    pasta = candidata / 'Conferencia/ordem2'
    inventario = json.loads((pasta / 'competicoes-por-pais.json').read_bytes())
    publicacao = json.loads((pasta / recibo).read_bytes())
    world = 'SiderAddons/modules/fl26world.txt'
    segundo_world = 'SiderAddons/livecpk/_FL26Brasil/fl26world.txt'
    assert digest(candidata / world) == digest(candidata / segundo_world) == publicacao['sha256_receita']
    assert inventario['sha256_receita'] == publicacao['sha256_receita']
    banco = candidata / 'SiderAddons/livecpk/_FL26Brasil/common/etc/pesdb'
    for nome, sha in publicacao['sha256_banco'].items():
        assert digest(banco / nome) == sha, nome
    modulos = (('fl26brasil.dll', 'sha256_dll'), ('fl26join.dll', 'sha256_join'),
               ('brasil_config.lua', 'sha256_leitor_lua'))
    for nome, chave in modulos:
        for caminho in ('SiderAddons/modules', 'FL26 Mod Studio/pack/modules'):
            assert digest(candidata / caminho / nome) == publicacao[chave], nome
    paises = {}
    for pais, (liga, *copas) in ORIGENS.items():
        catalogo = {
            r['rid']: {'cid': c['cid'], 'rid': r['rid'], 'nome': r['nome']}
            for c in inventario['paises'][pais] for r in c['regulamentos']
        }
        origens = [catalogo[rid] for rid in (liga, *copas)]
        assert len({r['cid'] for r in origens}) == len(origens)
        paises[pais] = {'liga': origens[0], 'copas_a_conferir_por_edicao': origens[1:]}
    regionais = json.loads((pasta / 'selecoes-regionais.json').read_bytes())
    excluidos = sorted(regionais['nopool'])
    assert len(excluidos) == len(set(excluidos)) == regionais['verification']['regional_nopool']
    copa_pais = publicacao.get('copa_pais')
    if copa_pais:
        ids = copa_pais['tids']
        assert len(ids) == len(set(ids)) == copa_pais['selecoes'] and set(ids).isdisjoint(excluidos)
        excluidos = sorted([*excluidos,*ids])
    exclusao_ativa = {
        int(tid) for linha in (candidata / world).read_text(encoding='utf-8').splitlines()
        if linha.startswith('nopool ') for tid in linha.split()[1:]
    }
    assert set(excluidos) <= exclusao_ativa
    leitores = LEITORES.copy()
    if publicacao.get('final_copa_brasil'):
        leitores.update({
            29: ('fl26_swiss_br_closed_order', 'handle', '20 clubes após 38 jogos por clube, com os bits do handle preservados'),
            31: ('fl26_swiss_brcup_finalists', 'Team ID', 'campeão e vice na fase 53 concluída, conforme o calendário da edição'),
        })
    copa_recarga = publicacao.get('finalistas_copa_brasil')
    if copa_recarga:
        leitores[31] = ('fl26_swiss_brcup_finalists', 'Team ID',
                        'campeão e vice na fase 53 concluída, inclusive após recarga sem as partidas da edição')
    return {
        'versao': 1,
        'estado': 'inventário para composição em bancada',
        'verificacoes_da_publicacao': publicacao['verificacoes'],
        'edicao_de_abertura': 2027,
        'sha256': {k: publicacao[k] for k in ('sha256_receita', 'sha256_banco', *(k for _,k in modulos))},
        'capacidade': {k: publicacao[k] for k in ('registros', 'blocos_na_carga', 'limite_blocos',
                                                'calendarios_na_carga', 'limite_calendarios', 'limite_grades')},
        'paises': paises,
        'identidade': 'Converter handles por deslocamento de 14 bits. Os Team IDs já convertidos devem ser preservados.',
        'selecoes_regionais_excluidas': excluidos,
        'leitores_conferidos_na_fonte': {
            rid: {'funcao': nome, 'tipo': tipo, 'resultado': resultado}
            for rid, (nome, tipo, resultado) in leitores.items()
        },
        'retencao_base': {
            'configurar': 'fl26_swiss_keep_closure',
            'tabela': 'fl26_swiss_kept_table',
            'vencedor': 'fl26_swiss_kept_winner',
            'pendente': 'Exigir a cardinalidade esperada. Zero representa ausência e alguns leitores devolvem negativo quando inativos.',
        },
        'confirmar_na_composicao': [
            'Fonte da classificação acumulada nas ligas com múltiplas fases.',
            'Recarga dos fechos por edição, incluindo as tabelas retidas das Copas da Liga de Chile e Equador.',
            'Copa BetPlay exige validar a elegibilidade do campeão na elite da edição seguinte.',
            'Origem do campo inicial, atos, licenças e reenquadramento expresso da edição.',
            'Excluir seleções OFI/UFI e equivalentes de todos os campos continentais de clubes.',
            *(['Copa do Brasil: o leitor do RID 31 requer a final ainda no calendário. O estado retém o campeão. Confirmar o vice após a remoção das partidas.']
              if publicacao.get('final_copa_brasil') and not copa_recarga else []),
            *(['Copa do Brasil: em carreiras anteriores à retenção do par, a recuperação do vice depende da final no calendário.']
              if copa_recarga else []),
        ],
    }


if __name__ == '__main__':
    pasta, recibo, saida = sys.argv[1:]
    dados = contrato(Path(pasta).resolve(strict=True), recibo)
    Path(saida).write_text(json.dumps(dados, ensure_ascii=False, indent=2) + '\n', 'utf8')
