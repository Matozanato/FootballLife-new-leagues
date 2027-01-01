import argparse
import json
from pathlib import Path
import unittest

from interligas import EDICAO, clube_habilitado, conferir, linha_intermedia, simular_edicao


def cenarios():
    complementares = [s[2] for s in EDICAO['series']]
    voltas = [((0, 1), s[1] if s[5] < s[6] else None) for s in EDICAO['series']]
    saidas = []
    for vagas in (complementares[:2], complementares[2:4]):
        partidas = {}

        def placar(fase, jogos):
            resultados = [(0, 2) if b == vagas[0] else (2, 0) for _, b in jogos]
            if fase == 'final':
                rodada = [(1, 1, vagas[0])]
            elif fase == 'grupos':
                rodada = resultados
            else:
                rodada = [(ida, ida[::-1], None) for ida in resultados]
            partidas[fase] = {'jogos': jogos, 'placares': rodada}
            return rodada

        saidas.append({'voltas': voltas, 'vagas': vagas, 'resultados': partidas,
                       'apuração': simular_edicao(voltas, vagas, placar)})
    return saidas


def releitura(salvo):
    def placar(fase, jogos):
        dados = salvo['resultados'][fase]
        if dados['jogos'] != [list(j) for j in jogos]:
            raise ValueError('Os mandos salvos não correspondem à fase reaberta')
        return dados['placares']

    return simular_edicao(salvo['voltas'], salvo['vagas'], placar)


class InterligasEncadeamento(unittest.TestCase):
    def test_duas_vagas_parametrizadas_mudam_final_e_indicacao(self):
        selecionados, _ = conferir()['vencedores_simulados']
        complementares = [s[2] for s in EDICAO['series']]
        voltas = [((0, 1), s[1] if s[5] < s[6] else None) for s in EDICAO['series']]

        def simular(vagas):
            def placar(fase, jogos):
                resultados = [(0, 2) if b == vagas[0] else (2, 0) for _, b in jogos]
                if fase in ('grupos', 'final'):
                    return resultados
                return [(ida, ida[::-1], None) for ida in resultados]
            return simular_edicao(voltas, vagas, placar)

        um = simular(complementares[:2])
        dois = simular(complementares[2:4])
        self.assertEqual(um['campea'], 'Yby Yauense')
        self.assertEqual(dois['campea'], 'Liberación')
        self.assertEqual(um['campo_dezoito'][:16], selecionados)
        self.assertTrue(um['projecao'])
        self.assertNotIn('clube_indicado', um)
        for vagas in ([], [selecionados[0], complementares[0]], [complementares[0]] * 2):
            with self.assertRaises(ValueError):
                simular(vagas)

    def test_recarga_e_ato_simulado_do_clube(self):
        recarregados = json.loads(json.dumps(cenarios()))
        for i, dados in enumerate(recarregados):
            estado = releitura(dados)
            self.assertEqual(json.loads(json.dumps(estado)), dados['apuração'])
            self.assertEqual([len(v) for v in estado['grades'].values()], [9, 9, 2, 1])
            liga = estado['campea']
            clube = 88000+i
            licenca = (2028, clube, 'ato simulado de bancada')
            self.assertEqual(clube_habilitado(EDICAO, liga, (2028, liga, clube, licenca), {clube: liga}, set()), clube)
            baixas = [73512, 73517, 73526]
            campo = [*range(79600, 79613), baixas[i]]
            args = EDICAO, liga, (2028, liga, clube, licenca), {clube: liga}, set(), baixas, campo
            assert linha_intermedia(*args).split() == [
                'jline', 'fl26_join_apf_interligas',
                *map(str, (2028, clube, 1 << i, *baixas, *campo)),
            ]
            for invalido in (campo[:-1], [*campo[:-1], campo[0]], [*campo[:-1], clube]):
                with self.assertRaises(ValueError):
                    linha_intermedia(*args[:-1], invalido)
            with self.assertRaises(ValueError):
                clube_habilitado(EDICAO, recarregados[1-i]['apuração']['campea'], (2028, liga, clube, licenca),
                                  {clube: liga}, set())
            with self.assertRaises(ValueError):
                linha_intermedia(args[0], recarregados[1-i]['apuração']['campea'], *args[2:])


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--saida', type=Path)
    a = p.parse_args()
    resultado = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(InterligasEncadeamento))
    if not resultado.wasSuccessful():
        raise SystemExit(1)
    if a.saida:
        dados = {'edicao': EDICAO['edicao'], 'oficial': False,
                 'hipotese': 'Nove confrontos, três triangulares, melhor vice, semifinais e final única. '
                             'As duas vagas dadas a derrotadas são entradas do cenário. '
                             'Empate integral nos triangulares conserva a ordem de entrada.',
                 'licenca': 'Os Team IDs 88000 e 88001 e suas licenças são atos simulados do teste de recarga.',
                 'cenarios': cenarios()}
        a.saida.write_text(json.dumps(dados,ensure_ascii=False,indent=2)+'\n', 'utf8')
