from collections import Counter
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from clubes import VAGAS_2025, abrir, classificar, copia_save, intercontinental, mundial, participantes, pontos, sorteio, temporada


class Ciclos(unittest.TestCase):
    def test_duas_carreiras_e_dois_mundiais(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = str(uuid4()), str(uuid4())
            db, outra = abrir(tmp, a), abrir(tmp, b)
            try:
                save = Path(tmp) / "synthetic-checkpoint"
                save.write_bytes(b"checkpoint da primeira carreira")
                pais, conf = {}, {}
                for i, sigla in enumerate(VAGAS_2025, 1):
                    for j in range(20):
                        t = i*100 + j
                        pais[t], conf[t] = (sigla,j), sigla
                sede = 777
                pais[sede], conf[sede] = ("sede",0), "CONCACAF"
                campos = []
                for ano in range(2025,2033):
                    for i, sigla in enumerate(VAGAS_2025,1):
                        pool = {i*100+j: 20-j for j in range(20)}
                        temporada(db, ano, sigla, i*100+ano-2025, pool)
                    ic = intercontinental(db, ano, lambda fase,x,y:y)
                    self.assertEqual(len(ic),5)
                    if ano in (2028,2032):
                        campo = participantes(db, ano, sede, pais, {})
                        self.assertEqual(len(campo),len(set(campo)))
                        grupos = sorteio([campo[k:k+8] for k in range(0,32,8)], conf, pais, ano)
                        for g in grupos:
                            self.assertEqual(len({pais[t] for t in g}),4)
                            for c,n in Counter(conf[t] for t in g).items():
                                self.assertLessEqual(n, 2 if c=="UEFA" else 1)
                        jogos = mundial(db, ano+1, grupos, lambda g,x,y:(int(x>y),int(x<y)),
                                        lambda n,x,y:x, dict.fromkeys(campo,0), {})
                        self.assertEqual(len(jogos),63)
                        campos.append(campo)
                    if ano == 2028:
                        copia_save(db,tmp,a,save)
                self.assertNotEqual(set(campos[0]),set(campos[1]))
                self.assertEqual(db.execute("SELECT count(*) FROM torneios").fetchone()[0],10)
                self.assertEqual(outra.execute("SELECT count(*) FROM torneios").fetchone()[0],0)
                with self.assertRaises(ValueError):
                    copia_save(db,tmp,b,save,restaurar=True)
                db.close()
                db = abrir(tmp,a)
                copia_save(db,tmp,a,save,restaurar=True)
                self.assertEqual(db.execute("SELECT max(ano) FROM campeoes").fetchone()[0],2028)
                with self.assertRaises(ValueError):
                    participantes(db,2032,sede,pais,{})
            finally:
                db.close()
                outra.close()

    def test_desempate_exacto(self):
        resultados = [(a,b,0,0) for a in range(4) for b in range(a+1,4)]
        with self.assertRaises(ValueError):
            classificar(range(4),resultados,dict.fromkeys(range(4),0),{})
        self.assertEqual(classificar(range(4),resultados,{0:0,1:0,2:-1,3:-2},{0:2,1:1}),[1,0,2,3])
        self.assertEqual(pontos("UEFA",3,1,3,oitavas=True),17)
        self.assertEqual(pontos("CAF",3,1,3),19)


if __name__ == "__main__":
    unittest.main()
