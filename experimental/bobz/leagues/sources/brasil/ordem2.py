"""Compõe a abertura brasileira sobre uma candidata e confere banco, receita e módulo nativo."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from montar_receita import DIR, EDICAO, integrar, require
from regulamentos import simular

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from expandir import RECIPE, cid, index, read_world, table_dir, u32


def valores(linhas, tag):
    linhas = [linha[len(tag):].split() for linha in linhas if linha.startswith(tag + ' ')]
    require(len(linhas) == 1, f'Diretiva ausente ou duplicada: {tag}')
    return list(map(int, linhas[0]))


def receita_abertura(original):
    conteudo, regionais = integrar(original)
    linhas = conteudo.decode('utf8').splitlines(keepends=True)
    tag = 'xline fl26_swiss_brcup_'
    ano, *campo = valores(linhas, tag + 'seed')
    ano_rnc, *rnc = valores(linhas, tag + 'rnc')
    require(ano == ano_rnc == 2027 and len(set(campo)) == len(campo) == len(rnc) == 128
            and set(campo) == set(rnc), 'Inscritos e RNC da Copa do Brasil incompatíveis')
    require(campo[103:105] == [73413, 73399], 'Campeões regionais ausentes na terceira fase')
    # Primavera ocupava a vaga da Copa Paulista de 2025. O vice de 2026 é o União São João.
    if 76871 not in campo:
        require(76452 in campo[:36], 'A vaga anterior de SP diverge da referência')
        pos = rnc.index(76452)
        require(rnc[pos:] == sorted(rnc[pos:]) and all(x < 76871 for x in rnc[pos:]),
                'Ordem dos clubes sem RNC diverge da abertura')
        rnc.remove(76452)
        rnc.append(76871)
        fase = set(campo[:36]) - {76452} | {76871}
        ordem = [clube for clube in rnc if clube in fase]
        campo[:36] = [c for par in zip(ordem[:18], reversed(ordem[18:]), strict=True) for c in par]
        for i, linha in enumerate(linhas):
            for chave, lista in [('seed', campo), ('rnc', rnc)]:
                if linha.startswith(tag + chave + ' '):
                    fim = linha[len(linha.rstrip('\r\n')):]
                    linhas[i] = f'{tag}{chave} {ano} ' + ' '.join(map(str, lista)) + fim
    require(76871 in campo[:36] and 76871 in rnc, 'União São João fora da primeira fase')
    return ''.join(linhas).encode('utf8'), regionais


def conferir(candidata, conteudo, regionais):
    sider = candidata / 'SiderAddons'
    mundo = sider / 'livecpk/_FL26Brasil'
    banco = table_dir(mundo)
    clubes = index(banco/'Team.bin','Team')
    ligas = read_world(mundo/RECIPE)[1]
    inscricoes = {}
    for row in index(banco/'CompetitionEntry.bin','CompetitionEntry').values():
        inscricoes.setdefault(cid(row,8,11), []).append(u32(row,0))
    def campo(chave):
        ids = inscricoes[chave]
        require(len(ids) == len(set(ids)) and set(ids) <= clubes.keys(), f'Inscrição inválida no CID {chave}')
        return ids
    def nome(tid):
        return clubes[tid][0x170:0x1b6].split(b'\0',1)[0].decode('utf8')
    for rid, tamanho in [(12,16),(1024,24)]:
        require(len(campo(ligas[rid]['cid'])) == tamanho, f'Quadro divergente no RID {rid}')
    a4, bezinha = campo(ligas[12]['cid']), campo(ligas[1024]['cid'])
    require(set(a4).isdisjoint(bezinha) and {76769,76994} <= set(a4)
            and {77722,77723} <= set(bezinha), 'A4 e Bezinha incompatíveis')
    divisao_d = [t for r in (337,*range(965,980)) for t in campo(ligas[r]['cid'])]
    require(len(divisao_d) == len(set(divisao_d)) == 96 and 76861 in divisao_d, 'São José-SP ausente da Série D')
    for chave, campeonato in [(933,'copa_verde'),(807,'copa_paulista')]:
        require(set(campo(chave)) == {t for g in regionais[campeonato]['grupos'] for t in g},
                f'Lista de clubes divergente para {campeonato}')
    linhas = conteudo.decode().splitlines()
    rotas = valores(linhas,'jline fl26_join_br_cup_routes')
    require(rotas[3:9] == [1017,52,0,1017,52,1] and [1015,72,2] in
            [rotas[i:i+3] for i in range(72,len(rotas),3)], 'Rotas nacionais divergentes')
    # O registrador depende da ordem brcup → seed → rnc. Cada chamada usa a DLL distribuída.
    dll = ctypes.CDLL(str((sider/'modules/fl26brasil.dll').resolve()))
    resultado = {}
    for chave, esperado in [('fl26_swiss_brcup',9),('fl26_swiss_brcup_seed',128),('fl26_swiss_brcup_rnc',128)]:
        v = valores(linhas,'xline ' + chave)
        func = getattr(dll,chave)
        func.argtypes = [ctypes.POINTER(ctypes.c_uint32),ctypes.c_int]
        resultado[chave] = func((ctypes.c_uint32 * len(v))(*v),len(v))
        require(resultado[chave] == esperado, 'Registrador recusou ' + chave)
    sumulas = json.loads((DIR/'resultados_oficiais_2026.json').read_bytes())
    replay = {}
    for torneio, jogos in sumulas.items():
        desconto = {76860:10} if torneio == 'copa_paulista' else {}
        final, partidas = simular(torneio,regionais[torneio]['grupos'],EDICAO[torneio],2026,
                                  placares=jogos,descontos=desconto)
        replay[torneio] = {'jogos':len(partidas),'penaltis':[j[0] for j in jogos if len(j)>7],**final}
    require(replay['copa_verde']['copa_do_brasil_fase_3']==[73413,73399]
            and replay['copa_verde']['copa_verde']==73413 and replay['copa_paulista']['campeao']==76861
            and replay['copa_paulista']['vice']==76871,'Replay diverge do desfecho publicado')
    return {'sha256_receita':hashlib.sha256(conteudo).hexdigest(), 'registros_nativos':resultado,
            'replay_sumulas_2026':replay,
            'a4':list(map(nome,a4)), 'bezinha':list(map(nome,bezinha)),
            'grupos':{n:[[nome(i) for i in g] for g in dados['grupos']] for n,dados in regionais.items()},
            'vagas_de_abertura':{'serie_d':nome(76861), 'copa_do_brasil_fase_1':nome(76871),
                                  'copa_do_brasil_fase_3':[nome(73413),nome(73399)]}}


def preparar(candidata, destino):
    candidata = candidata.resolve(strict=True)
    destino = destino.resolve()
    require(not destino.exists() and not destino.is_relative_to(candidata), 'Escolha um destino novo fora da candidata')
    sider = candidata/'SiderAddons'
    rels = ['modules/fl26world.txt','livecpk/_FL26Brasil/fl26world.txt']
    original = (sider/rels[0]).read_bytes()
    require((sider/rels[1]).read_bytes() == original, 'As duas receitas de origem divergem')
    novo, regionais = receita_abertura(original)
    evidencia = conferir(candidata, novo, regionais)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destino.parent) as tmp:
        camada = Path(tmp)/'camada'
        for rel in rels:
            caminho = camada/'SiderAddons'/rel
            caminho.parent.mkdir(parents=True)
            caminho.write_bytes(novo)
        relatorio = camada/'Conferencia/brasil-ordem2.json'
        relatorio.parent.mkdir()
        relatorio.write_text(json.dumps(evidencia,ensure_ascii=False,indent=2)+'\n','utf8')
        camada.rename(destino)
    return evidencia


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('candidata', type=Path)
    cli.add_argument('camada', type=Path)
    args = cli.parse_args()
    print(preparar(args.candidata,args.camada)['vagas_de_abertura'])
