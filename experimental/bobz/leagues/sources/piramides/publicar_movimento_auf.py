"""Aplica a composição D→C após validar os quatro consumidores e as duas receitas."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

from auditar import DIR, RECIPE
from equador import conferir
from pacena import sha

sys.path.insert(0, str(DIR.parent / 'ordem2/uruguai'))
from promocao_d import receita


def publicar(candidata, anterior, nova):
    sider = candidata / 'SiderAddons'
    mundos = [sider / 'modules' / RECIPE, sider / 'livecpk/_FL26Brasil' / RECIPE]
    original = mundos[0].read_bytes()
    if mundos[1].read_bytes() != original:
        raise ValueError('As receitas anteriores divergem')
    antigo, novo = [json.loads((p / 'resultado.json').read_text('utf8')) for p in (anterior, nova)]
    if antigo.get('ligacao_d_c') or not (antigo['ligacao_b_c'] and novo['ligacao_d_c']):
        raise ValueError('Composições incompatíveis com a ligação D→C')
    arquivos = {}
    recibo = {}
    for nome, chave in [('fl26brasil.dll', None), ('fl26join.dll', 'join')]:
        de, para = [v[chave] if chave else v for v in (antigo, novo)]
        fonte = nova / ('join' if chave else 'brasil') / nome
        dados = fonte.read_bytes()
        alvos = [sider/'modules'/nome, candidata/'FL26 Mod Studio/pack/modules'/nome]
        if sha(dados) != para['sha256'] or any(sha(p.read_bytes()) != de['sha256'] for p in alvos):
            raise ValueError('Composição de origem ou destino divergente em '+nome)
        arquivos.update(dict.fromkeys(alvos, dados))
        recibo[nome] = [de['sha256'], para['sha256']]
    atual = receita(original)
    if receita(atual) != atual:
        raise ValueError('As grades de ascenso se duplicaram na segunda aplicação')
    controles = conferir(nova/'brasil/fl26brasil.dll', atual)
    arquivos.update(dict.fromkeys(mundos, atual))
    backups = {p: p.read_bytes() for p in arquivos}
    gravados = []
    try:
        for p, valor in arquivos.items():
            with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
                tmp = Path(f.name)
                f.write(valor)
            try:
                tmp.replace(p)
            finally:
                tmp.unlink(missing_ok=True)
            gravados.append(p)
        if any(p.read_bytes() != valor for p, valor in arquivos.items()):
            raise OSError('Falha ao verificar os arquivos gravados')
    except OSError:
        for p in gravados:
            p.write_bytes(backups[p])
        raise
    return {'modulos': recibo, 'receita': sha(atual), 'controles': controles}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('candidata', 'anterior', 'nova'):
        p.add_argument(k, type=Path)
    print(json.dumps(publicar(**vars(p.parse_args())), indent=2))
