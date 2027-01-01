"""Reabre a inscrição de seleções no formato da candidata e em leitores nativos."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from abertura import PROJECT, cid, index, table_dir, u32, validate
from bezinha.montar import bits, texto

CANDIDATA = None


class InscricoesRegionaisTest(unittest.TestCase):
    def test_releitura_preserva_elencos_e_restringe_inscricoes(self):
        candidata = CANDIDATA or next((PROJECT/'entregas').glob('Ordem 2 -*'))
        mundo = candidata/'SiderAddons/livecpk/_FL26Brasil'
        bancada = PROJECT/'.work/ordem2-raiz'
        join = bancada/'peru-departamentos/locais-join-01'
        script = Path(__file__).with_name('selecoes_regionais_banco.py')
        with tempfile.TemporaryDirectory(dir=bancada) as temporario:
            saida = Path(temporario)/'registro'
            antes, depois = table_dir(mundo), table_dir(saida)
            if 878 in index(antes/'Competition.bin', 'Competition'):
                shutil.copytree(antes, depois)
                shutil.copy2(mundo/'fl26world.txt', saida)
                recibo = candidata/'Conferencia/ordem2/selecoes-regionais.json'
                validate(saida)
            else:
                processo = subprocess.run([sys.executable, script, candidata, saida, join], capture_output=True, text=True)
                self.assertEqual(processo.returncode, 0, processo.stderr)
                for tabela in ('Player', 'PlayerAssignment'):
                    self.assertEqual((depois/f'{tabela}.bin').read_bytes(), (antes/f'{tabela}.bin').read_bytes())
                self.assertEqual(validate(mundo, saida)['novos_clubes_sem_elenco'], list(range(80200, 80267)))
                recibo = saida/'selecoes-regionais.json'
            rel = json.loads(recibo.read_text('utf8'))
            ofi, ufi = (rel['competitions'][entidade] for entidade in ('ofi', 'ufi'))
            self.assertEqual([len(ofi['teams']), len(ufi['teams'])], [35, 32])
            self.assertEqual(ofi['teams']['Florida Capital'], 80200)
            self.assertEqual(ufi['teams']['Misionera del Sur'], 80247)
            times = index(depois/'Team.bin', 'Team')
            for dados, pais in ((ofi, 152), (ufi, 150)):
                r = {u32(row, 0): row[9] for row in index(depois/'CompetitionEntry.bin', 'CompetitionEntry').values()
                     if cid(row, 8, 11) == dados['cid']}
                self.assertEqual(sorted(r, key=r.get), dados['entries'])
                for nome, tid in dados['teams'].items():
                    self.assertEqual(texto(times[tid], 368, 70), nome)
                    self.assertEqual(bits(times[tid], 562, 9), pais)
                    self.assertFalse(times[tid][83] & 128)
            self.assertEqual(rel['verification']['native_field_sizes'], [3, 4, 4, 5, 4, 4, 4, 4, 3, 32])
            self.assertEqual(rel['verification']['regional_nopool'], 67)
            receita = saida/'fl26world.txt'
            raw = receita.read_bytes()
            receita.write_bytes(raw.replace(b'nopool 80200 ', b'nopool ', 1))
            with self.assertRaisesRegex(ValueError, 'nopool'):
                validate(saida)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--candidata', type=Path)
    args, unittest_args = parser.parse_known_args()
    CANDIDATA = args.candidata
    unittest.main(argv=[sys.argv[0], *unittest_args])
