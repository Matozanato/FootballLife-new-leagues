"""Comprova as identidades, a preservação nativa e a grade publicada pela FPF."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR))
from montar import BASE, CLUBES, DADOS, RECIPE, TABELAS, index, montar, table_dir, validar_tabela
from expandir import PROJECT, validate
sys.path.insert(0, str(DIR.parent/'brasil'))
from regulamentos import simular


class Bezinha(unittest.TestCase):
    def test_fontes_e_escudos(self):
        jogos = validar_tabela()
        self.assertEqual(set(jogos[18][0]), {76769, 76994})
        self.assertEqual(len(DADOS['placar_aos_90']), 150)
        self.assertEqual([DADOS['placar_aos_90'][str(n)] for n in (149,150)], [[2,0],[4,1]])
        self.assertEqual(sum(map(len, DADOS['atletas'].values())), 738)
        origem = json.loads((DIR/'escudos/origens.json').read_text('utf8'))
        self.assertEqual(set(map(int, origem)), {c[0] for c in CLUBES} - {76769, 76994})
        for tid, fonte in origem.items():
            arquivo = (DIR/'escudos'/(tid+'.png')).read_bytes()
            self.assertEqual(hashlib.sha256(arquivo).hexdigest(), fonte['sha256_png'])
        invalida = [j.copy() for j in DADOS['jogos']]
        invalida[1][3] = invalida[0][3]
        with self.assertRaises(ValueError):
            validar_tabela(invalida)

    def test_temporadas_com_primeira_fase_oficial(self):
        por_rodada = validar_tabela()
        grupos = [[c[0] for c in CLUBES[i:i+6]] for i in range(0,24,6)]
        for ano in (2026,2027,2028):
            resultado,jogos = simular('bezinha',grupos,[por_rodada[n] for n in range(1,11)],ano)
            self.assertEqual(len(jogos), 150)
            self.assertEqual(len(set(resultado['acesso_a4'])), 2)

    def test_extensao_aditiva(self):
        with tempfile.TemporaryDirectory(dir=DIR) as tmp:
            destino, csv = Path(tmp)/'extensao', Path(tmp)/'inscricoes.csv'
            r = montar(BASE, destino, csv)
            validate(BASE, destino)
            self.assertEqual((r['clubes_criados'],r['atletas_inscritos']), (22,490))
            self.assertEqual(len(r['coincidencias_preservadas']), 75)
            self.assertEqual(set(r['clubes_preservados']), {76769,76994})
            self.assertEqual({p.stem for p in table_dir(destino).glob('*.bin')}, set(TABELAS))
            for nome in TABELAS:
                antigos = index(table_dir(BASE)/(nome+'.bin'), nome)
                final = index(table_dir(destino)/(nome+'.bin'), nome)
                self.assertTrue(all(final[k] == valor for k,valor in antigos.items()), nome)
            def regras(raiz):
                return [l for l in (raiz/RECIPE).read_bytes().splitlines() if not l.startswith(b'game ')]
            self.assertEqual(regras(BASE), regras(destino))
            with self.assertRaises(ValueError):
                montar(BASE, destino, csv)

    def test_grade_no_escritor_c(self):
        zig = PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
        if not zig.exists():
            self.skipTest('Zig indisponível para recompilar a prova da grade')
        patch = (PROJECT/'docs/github/fl27-brazil-source-issue-167.patch').read_text('utf8')
        header = patch.split('diff --git a/tools/native/brasil_grid.h b/tools/native/brasil_grid.h\n',1)[1]
        adicoes = header.split('\ndiff --git ',1)[0].split('@@\n',1)[1].splitlines()
        self.assertTrue(all(l.startswith('+') for l in adicoes))
        rodadas = validar_tabela()
        jogos = [(r,a,b) for r in range(1,11) for a,b in rodadas[r]]
        entrada = [' '.join(str(c[0]) for c in reversed(CLUBES)), *(' '.join(map(str,j)) for j in jogos)]
        with tempfile.TemporaryDirectory(dir=DIR) as tmp:
            pasta=Path(tmp)
            (pasta/'brasil_grid.h').write_text('\n'.join(l[1:] for l in adicoes)+'\n','utf8')
            exe=pasta/'prova.exe'
            env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(pasta/'cache'),ZIG_LOCAL_CACHE_DIR=str(pasta/'local'))
            subprocess.run([str(zig),'cc','-O1','-I',str(pasta),str(DIR/'prova_grade.c'),'-o',str(exe)],env=env,check=True)
            resultado=subprocess.run([str(exe)],input='\n'.join(entrada),text=True,capture_output=True,check=True)
        lidos=[tuple(map(int,linha.split())) for linha in resultado.stdout.splitlines()]
        self.assertCountEqual(lidos,jogos)


if __name__=='__main__':
    unittest.main()
