"""Integra as tabelas publicadas e as opções da Copa Paulista a uma receita FL27 de bancada."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile

DIR = Path(__file__).resolve().parent
BASE = DIR.parents[1] / 'FL27BRASIL/SiderAddons/livecpk/_FL26Brasil/fl26world.txt'
EDICAO = json.loads((DIR / 'edicao_2026.json').read_text('utf8'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fase_grupos(jogos, grupos, turnos):
    times = {t for grupo in grupos for t in grupo}
    require(len(times) == sum(map(len, grupos)), 'Time duplicado entre grupos')
    esperado = {(a, b) for grupo in grupos for a in grupo for b in grupo if a != b}
    pares = Counter()
    for rodada in jogos:
        campo = [t for jogo in rodada for t in jogo]
        require(len(campo) == len(times) and set(campo) == times, 'Rodada com ausente ou duplicado')
        for a, b in rodada:
            require((a, b) in esperado, 'Confronto entre grupos ou consigo mesmo')
            pares[a, b] += 1
    for a, b in esperado:
        require(pares[a,b] + pares[b,a] == turnos, f'Número de confrontos inválido: {a}, {b}')
        if turnos == 2:
            require(pares[a,b] == 1, f'Mando repetido: {a}, {b}')


def grupos_nativos(v):
    grupos, pos = [], 8
    for _ in range(v[6]):
        size = v[pos]
        grupos.append(v[pos+1:pos+1+size])
        pos += 1 + size
    return grupos, v[pos:]


def integrar(original, escolha=None):
    linhas = original.decode('utf-8').splitlines(keepends=True)
    def comando(tag):
        indices = [i for i, linha in enumerate(linhas) if linha.startswith(tag + ' ')]
        require(len(indices) == 1, f'Diretiva ausente ou duplicada: {tag}')
        i = indices[0]
        return i, list(map(int, linhas[i][len(tag):].split()))
    def gravar(i, tag, valores):
        terminador = linhas[i][len(linhas[i].rstrip('\r\n')):]
        linhas[i] = tag + ' ' + ' '.join(map(str,valores)) + terminador
    resumo = {}
    for reg, cup, nome, turnos in [(1020,1017,'copa_verde',1),(72,73,'copa_paulista',2)]:
        _, regras = comando(f'xline fl26_swiss_brregional {reg}')
        require(regras[:2] == [cup, 2026], f'Outra edição ou RID de mata-mata para {nome}')
        grupos, _ = grupos_nativos([reg, *regras])
        tag = f'xline fl26_swiss_brgrid {reg}'
        idx, atual = comando(tag)
        partidas = EDICAO[nome]
        fase_grupos(partidas, grupos, turnos)
        novo = [(n, a, b) for n, rodada in enumerate(partidas, 1) for a, b in rodada]
        require(atual[1:3] == [len(partidas),len(novo)] and len(atual[3:]) == 3 * len(novo), f'Grade incompatível para {nome}')
        anterior = set(zip(atual[3::3], atual[4::3], atual[5::3]))
        resumo[nome] = {'regulamento':reg, 'grupos':grupos, 'jogos':len(novo), 'confrontos_ou_mandos_alterados':len(set(novo)-anterior)}
        gravar(idx, tag, atual[:3] + [v for jogo in novo for v in jogo])
    # As duas rotas leem a mesma ordem final da seletiva. O bit 8 pula o campeão na Série D.
    if escolha:
        require(escolha in ('serie_d', 'copa_do_brasil'), 'Escolha de vaga desconhecida')
        for tag, inicio, valor in [('jline fl26_join_br_selective',0,390 if escolha=='copa_do_brasil' else 134),
                                   ('jline fl26_join_br_cup_routes',72,1 if escolha=='copa_do_brasil' else 2)]:
            idx, v = comando(tag)
            offsets = [p for p in range(inicio,len(v)-2,3) if v[p:p+2]==[1015,72]]
            require(len(offsets)==1, f'Rota de SP não identificada em {tag}')
            pos = offsets[0]+2
            allowed = (134,390) if inicio == 0 else (1,2)
            require(v[pos] in allowed, f'Contrato de SP desconhecido em {tag}')
            v[pos] = valor
            gravar(idx,tag,v)
    return ''.join(linhas).encode('utf8'), resumo


def montar(receita, saida, escolha=None):
    require(not saida.exists(), f'A saída já existe: {saida}')
    conteudo, resumo = integrar(receita.read_bytes(), escolha)
    with tempfile.TemporaryDirectory(dir=saida.parent) as tmp:
        stage = Path(tmp)/'receita'
        for rel in ('modules/fl26world.txt','livecpk/_FL26Brasil/fl26world.txt'):
            dst = stage / rel
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(conteudo)
            require(dst.read_bytes()==conteudo, f'Falha de releitura: {rel}')
        stage.rename(saida)
    return {'sha256':hashlib.sha256(conteudo).hexdigest(),**resumo}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('saida',type=Path)
    parser.add_argument('--receita',type=Path,default=BASE)
    parser.add_argument('--escolha',choices=['copa_do_brasil','serie_d'],help='escolha do campeão para esta bancada isolada')
    args=parser.parse_args()
    try:
        print(json.dumps(montar(args.receita,args.saida,args.escolha),ensure_ascii=False,indent=2))
    except (OSError,ValueError) as exc:
        parser.exit(1,f'Erro: {exc}\n')
