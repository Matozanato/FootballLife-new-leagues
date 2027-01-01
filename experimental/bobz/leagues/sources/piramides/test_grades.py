import sys,unittest
from copy import deepcopy
from pathlib import Path

from grades import GRADES,LIGAS,gerar,montar,validar_dll
from auditar import PROJECT, RECIPE, catalogo


class GradesDaCandidata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sider = PROJECT / 'entregas/Ordem 1 - Capacidade de competicoes/SiderAddons'
        mundo = cls.sider / 'livecpk/_FL26Brasil'
        cls.campos = catalogo(mundo)
        cls.original = (mundo / RECIPE).read_bytes()

    def test_quatro_grades_e_preservacao(self):
        receita = montar(self.original, self.campos)
        self.assertEqual(receita, montar(receita, self.campos))
        antigas = self.original.decode('utf8').splitlines()
        atuais = receita.decode('utf8').splitlines()
        self.assertEqual(len(antigas) + 4, len(atuais))
        for antes, depois in zip(antigas, atuais):
            if antes.startswith(('xline fl26_swiss_br_dates ', 'xline fl26_swiss_br_fixture_days ')):
                self.assertTrue(depois.startswith(antes + ' '))
            else:
                self.assertEqual(antes, depois)
        for rid, (pais, n) in LIGAS.items():
            campo = map(int,self.campos[pais][str(rid)]['clubes'])
            jogos, datas, _ = gerar(rid, campo, GRADES[str(rid)]['rodadas'])
            self.assertEqual(jogos[3], n*(n-1))
            self.assertEqual(datas[1], 2*(n-1))
        self.assertEqual(validar_dll(self.sider/'modules/fl26brasil.dll', receita)['fl26_swiss_brgrid'],100)

    def test_rejeita_inscricao_duplicada_e_partida_repetida(self):
        times = list(map(int, self.campos['chile']['67']['clubes']))
        rounds = deepcopy(GRADES['67']['rodadas'])
        rounds[0][0][1] = rounds[0][1][1]
        with self.assertRaises(ValueError):
            gerar(67, times, rounds)
        rounds = deepcopy(GRADES['67']['rodadas'])
        rounds[1] = [[rounds[1][0][0], a, b] for _,a,b in rounds[0]]
        with self.assertRaises(ValueError):
            gerar(67, times, rounds)


if __name__ == '__main__':
    unittest.main()
