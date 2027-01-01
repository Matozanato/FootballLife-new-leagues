"""Relê as evidências físicas na sequência em que foram compostas."""
import json

CAMADAS = (
    'colombia-c2', 'utcubamba', 'metro-ufi', 'dimayor', 'bagua-cumba',
    'bagua-apf-metro', 'auf-apf', 'vinculos', 'copa-pais', 'v3', 'pisco', 'final-copa-brasil',
    'pichincha-abertura', 'finalistas-copa-brasil', 'pisco-grupos', 'tarija-apf', 'simon-acf', 'brasil-abertura', 'ordem3-producao',
)
MODULO_SEM_RECEITA = {'metro-ufi', 'dimayor', 'auf-apf', 'vinculos', 'v3',
                     'final-copa-brasil', 'finalistas-copa-brasil'}


def ultima_camada(conf, inicio):
    base = json.loads((conf/f'{inicio}-copia-integrada.json').read_bytes())
    for nome in CAMADAS[CAMADAS.index(inicio)+1:]:
        recibo = conf/f'{nome}-copia-integrada.json'
        if not recibo.is_file():
            continue
        dados = json.loads(recibo.read_bytes())
        assert all(base[k] == h for k,h in dados['origem'].items()), recibo
        if nome in MODULO_SEM_RECEITA:
            assert dados['sha256_receita'] == base['sha256_receita'], recibo
        base = dados
    return base
