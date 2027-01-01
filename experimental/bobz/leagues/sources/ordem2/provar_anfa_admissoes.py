from pathlib import Path
import argparse
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / 'expansao/ordem2'), str(PROJECT / 'expansao')]
from caliente_integrar import ZIG
from chile_anfa import EDICAO, apurar, virada
from expandir import RECIPE, cid, index, table_dir, u32
sys.path.insert(0, str(PROJECT / 'expansao/ordem2/uruguai'))
from test_nativo import preparar_fonte


def amostra(candidata):
    mundo = candidata / 'SiderAddons/livecpk/_FL26Brasil'
    banco = table_dir(mundo)
    clubes = index(banco / 'Team.bin', 'Team')
    receita = (mundo / RECIPE).read_text(encoding='utf8').splitlines()
    cids = {int(re.search(r'cid=(\d+)', l)[1]) for l in receita
            if l.startswith('league ') and 'country=147' in l}
    cids.add(23)
    campos = {c: [] for c in cids}
    for row in index(banco / 'CompetitionEntry.bin', 'CompetitionEntry').values():
        c = cid(row, 8, 11)
        if c in campos:
            campos[c].append(u32(row, 0))

    historico = apurar()
    antigo = {g: [v[0] for v in EDICAO['tabelas'][g]] for g in 'ANS'}
    assert set(antigo['A']) == set(campos[205])
    assert set(antigo['N'] + antigo['S']) == set(campos[542])
    assert all(t in clubes for ids in campos.values() for t in ids)
    segunda = [73463, 73462, 73460]
    ascenso = [73463 if t == 73445 else t for t in campos[224]]
    pro = campos[23]
    seg_campo = [73445 if t == segunda[0] else t for t in campos[225]]
    assert len(pro) == len(ascenso) == 16 and len(seg_campo) == 14
    assert not (set(pro) & set(ascenso) | set(pro) & set(seg_campo) | set(ascenso) & set(seg_campo))
    origens = [[j[1], j[2]] for j in EDICAO['mata_mata']['promocao'][::2]]
    for alt in (False, True):
        promovidos = historico['promocao'][:]
        if alt:
            promovidos[0], = set(origens[0]) - {promovidos[0]}
        perdedores = [next(t for t in par if t != v) for par, v in zip(origens, promovidos, strict=True)]
        ativos = dict(historico, promocao=promovidos)
        direitos = [*historico['A_acessos'], *historico['A_descensos'], *promovidos, *perdedores,
                    *historico['B_acessos'], *historico['B_descensos'], historico['B_titulo']]
        # A candidata contém o quadro atual. Estes lugares marcam as futuras licenças da B só na prova.
        convidados = list(range(79801, 79807))
        assert not set(convidados) & clubes.keys()
        for licencas in ((0, 0), (segunda[1], 0), (0, segunda[2]), tuple(segunda[1:])):
            esperado = virada(segunda[1:], (*historico['A_acessos'], *licencas), convidados, ativos)
            b = set(esperado['B'])
            zonas = [[t for t in antigo[g] if t in b] for g in 'NS']
            novos = iter(sorted(b - set(antigo['N'] + antigo['S'])))
            for zona in zonas:
                zona.extend(next(novos) for _ in range(14 - len(zona)))
            ato = [2027, *historico['A_acessos'], *licencas, *zonas[0], *zonas[1]]
            yield [len(esperado['A']), *seg_campo, *antigo['A'], *antigo['N'], *antigo['S'],
                   *pro, *ascenso, *segunda, *direitos, *ato, *esperado['A']]


def provar_swiss(fonte, candidata, raiz, pasta):
    src = pasta / 'fonte-swiss'
    preparar_fonte(fonte.resolve(strict=True), src)
    exe = pasta / 'anfa-swiss.exe'
    subprocess.run([ZIG, 'cc', '-target', 'x86_64-windows-gnu', '-O2', '-UNDEBUG',
                    '-fno-sanitize=undefined', '-I', src, raiz / 'test_anfa_datas.c',
                    '-o', exe, '-lkernel32'], check=True)
    mundo = candidata / 'SiderAddons/livecpk/_FL26Brasil'
    tag = 'xline fl26_swiss_br_dates '
    linha, = [l for l in (mundo / RECIPE).read_text(encoding='utf8').splitlines() if l.startswith(tag)]
    total = list(map(int, linha[len(tag):].split()))
    datas = {}
    p = 0
    while p < len(total):
        rid, num = total[p:p+2]
        if rid == 325:
            datas[num] = total[p:p+2+num]
        p += 2 + num
    calendario = datas[26] + datas[30]
    for caso in amostra(candidata):
        n = caso[0]
        ids = caso[-n:]
        valores = [n, *ids, len(calendario), *calendario]
        subprocess.run([exe], input=' '.join(map(str, valores)), cwd=pasta, text=True, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('join', type=Path)
    parser.add_argument('candidata', type=Path)
    parser.add_argument('--swiss', type=Path)
    args = parser.parse_args()
    join = args.join.resolve(strict=True)
    raiz = Path(__file__).resolve().parent
    with TemporaryDirectory(dir=PROJECT / '.work/ordem2-raiz/chile-anfa') as d:
        pasta = Path(d)
        fonte = (join / 'campos_seriados.h').read_text(encoding='utf8')
        inicio = fonte.index('static void field_store(')
        fim = fonte.index('\nstatic int field_open(', inicio)
        (pasta / 'field_store_exato.h').write_text(fonte[inicio:fim], encoding='utf8')
        exe = pasta / 'anfa.exe'
        teste = shutil.copy2(raiz / 'test_anfa_admissoes.c', pasta)
        subprocess.run([ZIG, 'cc', '-O2', '-UNDEBUG', '-fno-sanitize=undefined',
                        '-I', join, '-I', pasta, teste, '-o', exe], check=True)
        for caso in amostra(args.candidata):
            subprocess.run([exe], input=' '.join(map(str, caso)), cwd=pasta, text=True, check=True)
        if args.swiss:
            provar_swiss(args.swiss, args.candidata, raiz, pasta)


if __name__ == '__main__':
    main()

