import argparse
from pathlib import Path

from selecoes_regionais_carreira import abertura_2027, testar_carreira_ofi


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('conferencia', type=Path)
    p.add_argument('fonte', type=Path)
    a = p.parse_args()
    dados = abertura_2027(a.conferencia)
    assert dados['listas']['corte'] == '2027-01-12'
    assert dados['regional']['inicio'] == '2027-01-16'
    assert dados['nacional']['inicio'] == '2027-03-06'
    testar_carreira_ofi(a.conferencia, a.fonte)
