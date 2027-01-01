"""Publica os dois módulos compostos que leem a grade e apuram o campeão do ascenso venezuelano."""
import argparse
import json
from pathlib import Path
import sys

from auditar import DIR, RECIPE
from equador import conferir
from pacena import sha

sys.path.insert(0, str(DIR.parent / 'brasil'))
from adesao_paulista import gravar


def publicar(candidata, anterior, nova):
    antigo, novo = [json.loads((p / 'resultado.json').read_text('utf8')) for p in (anterior, nova)]
    if antigo.get('futve2') or not novo.get('futve2'):
        raise ValueError('Recibos incompatíveis com a transição FUTVE 2')
    mods = [candidata/'SiderAddons/modules', candidata/'FL26 Mod Studio/pack/modules']
    receita = (mods[0] / RECIPE).read_bytes()
    if receita != (candidata/'SiderAddons/livecpk/_FL26Brasil' / RECIPE).read_bytes():
        raise ValueError('Receitas divergentes')
    arquivos, backups = {}, {}
    for nome, chave in [('fl26brasil.dll', 'brasil'), ('fl26join.dll', 'join')]:
        esperado = [(r if chave == 'brasil' else r['join'])['sha256'] for r in (antigo, novo)]
        dados = (nova / chave / nome).read_bytes()
        if sha(dados) != esperado[1]:
            raise ValueError('Fonte recompilada após o recibo ' + nome)
        alvos = [m / nome for m in mods]
        valores = [p.read_bytes() for p in alvos]
        if valores[0] != valores[1] or sha(valores[0]) not in esperado:
            raise ValueError('Consumidores divergentes em ' + nome)
        backups.update(zip(alvos, valores))
        arquivos.update(dict.fromkeys(alvos, dados))
    controles = conferir(nova/'brasil/fl26brasil.dll', receita)
    return {'arquivos':len(gravar(arquivos, backups)), 'controles':controles}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('candidata','anterior','nova'):
        parser.add_argument(k,type=Path)
    print(json.dumps(publicar(**vars(parser.parse_args())),indent=2))
