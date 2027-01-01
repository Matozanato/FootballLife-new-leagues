from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from primera_auf import EDICAO, apurar_2026, descenso, inicial, titulo_uruguai, vencedor


class PrimeraAUF(unittest.TestCase):
    def test_regulares_e_decisao(self):
        jogos = EDICAO['jogos']
        for chave, rodadas, largura in (('apertura', 15, 8), ('clausura', 15, 8),
                                       ('intermedio_a', 7, 4), ('intermedio_b', 7, 4)):
            pares = set()
            campos = defaultdict(list)
            for r, data, casa, fora, *_ in jogos[chave]:
                self.assertEqual(date.fromisoformat(data).year, 2026)
                pares.add(tuple(sorted((casa, fora))))
                campos[r].extend((casa, fora))
            self.assertEqual(len(pares), rodadas * largura)
            self.assertEqual(sorted(campos), list(range(1, rodadas + 1)))
            self.assertTrue(all(len(c) == len(set(c)) == 2 * largura for c in campos.values()))
        self.assertEqual({(r, a, b) for r, _, a, b, *_ in jogos['apertura']},
                         {(r, b, a) for r, _, a, b, *_ in jogos['clausura']})
        apurado = apurar_2026()
        self.assertEqual(apurado['anual'], EDICAO['tabela_anual'])
        self.assertEqual((apurado['apertura'], apurado['clausura'], apurado['intermedio']),
                         (73586, 73584, 1263))
        self.assertEqual(set(apurado['descensos']), set(EDICAO['descensos']))
        self.assertEqual(apurado['decisao'], {'semifinal': [73586, 73584]})
        anual = [r[0] for r in apurado['anual']]
        for ganhador in apurado['decisao']['semifinal']:
            self.assertEqual(titulo_uruguai(73586, 73584, anual, ganhador),
                             {'final_ida_volta': [ganhador, 1263]})
            self.assertEqual(titulo_uruguai(73586, 73584, anual, ganhador, ganhador),
                             {'campeao': ganhador, 'vice': 1263})
        self.assertEqual(descenso([[1, 90, 37], [2, 70, 37], [3, 40, 37],
                                   [4, 30, 37], [5, 40, 37], [6, 20, 37]], {}),
                         {'desempate': [3, 5]})

    def test_inicial_2027(self):
        anual = [r[0] for r in EDICAO['tabela_anual']]
        for terceiro in (73589, 73593):
            grupos = inicial(anual, EDICAO['descensos'], [73591, 73590, terceiro])
            self.assertEqual(grupos[0], [1263, 73580, 73584, 73574, 73576, 73583, 73575, terceiro])
            self.assertEqual(grupos[1], [73585, 73586, 1262, 73587, 73582, 73578, 73591, 73590])

    def test_copas_de_janeiro(self):
        jogos = EDICAO['jogos']['copa_liga']
        self.assertEqual(Counter(j[0] for j in jogos), {1: 8, 2: 4, 3: 2, 4: 1})
        for fase in range(1, 4):
            classificados = {vencedor(j) for j in jogos if j[0] == fase}
            self.assertEqual(classificados, {i for j in jogos if j[0] == fase + 1 for i in j[2:4]})
        self.assertEqual(vencedor(jogos[-1]), 73579)
        self.assertEqual(vencedor(EDICAO['jogos']['supercopa'][0]), 1263)


if __name__ == '__main__':
    if not unittest.main(argv=[sys.argv[0]], exit=False).result.wasSuccessful():
        sys.exit(1)
    if len(sys.argv)>1:
        from caliente_integrar import PROJECT, ZIG, dia
        from test_nativo import preparar_fonte
        from primera_auf import DIR
        with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/primera-auf') as temp:
            pasta=Path(temp)
            src=pasta/'fonte'
            preparar_fonte(Path(sys.argv[1]).resolve(strict=True),src,{
                'fl26swiss.c': {'static int rec_day(unsigned char* blk, uint16_t id)':
                                'return id<=qtd?(int)dates[id]:-1;'},
                'primera_auf_runtime.h': {'static void ur1_listar(const uint32_t* clubes)':
                                          'montar_grupos(clubes);return;'},
                'brasil_engine.h': {
                    'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
                    '                              const uint16_t dates[][2], const char* what)':
                    'return cadastrar(reg,kind,cl,n,dates);'},
            })
            exe=pasta/'primera-auf.exe'
            subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                            '-I',src,DIR/'test_primera_auf.c','-o',exe,'-lkernel32'],check=True)
            for variante in (0,1):
                numeros=[variante]
                for chave in ('apertura','clausura','intermedio_a','intermedio_b'):
                    for r,d,a,b,g,h,*_ in EDICAO['jogos'][chave]:
                        numeros.extend((r,dia(d),a,b,g,h))
                subprocess.run([exe],input=' '.join(map(str,numeros)),text=True,check=True,cwd=pasta)
