import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auditar
import regras


class Piramides(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mundo = auditar.catalogo(auditar.BASE)

    def ids(self, pais, rid):
        nomes = self.mundo[pais][str(rid)]['clubes']
        inverso = {nome: i for i, nome in nomes.items()}
        return [inverso[nome] for nome in auditar.FONTES[pais]['edicoes'][str(rid)]]

    def test_inscricoes_e_receita(self):
        per = self.mundo['peru']['344']
        self.assertEqual(per['nomes_da_edicao_ausentes'], ['Deportivo Binacional', 'San Marcos', 'Sport Huancayo'])
        self.assertFalse(auditar.comparar(self.mundo, auditar.catalogo(auditar.GIGA)))
        original = (auditar.BASE / auditar.RECIPE).read_bytes()
        nova = auditar.integrar(original)
        self.assertEqual(nova, auditar.integrar(nova))
        self.assertEqual(sum(a != b for a,b in zip(original.splitlines(), nova.splitlines())), 1)
        with self.assertRaises(ValueError):
            auditar.integrar(nova.replace(b'cuplow=0 cupn=16 name=Divisi', b'cuplow=0 cupn=24 name=Divisi'))

    def test_bolivia(self):
        liga = self.ids('bolivia',223)
        for campeao,vice in [(liga[0],liga[1]),(liga[9],liga[-1])]:
            vagas = regras.vagas_bolivia(liga,campeao,vice)
            self.assertEqual(len(set(vagas['libertadores'] + vagas['sudamericana'])), 8)
        grupos = [list(range(i,i+4)) for i in range(1,37,4)]
        tamanhos = [7,8,8,8,8,7,7,8,8]
        classificados = regras.simon_bolivar(grupos, [g[2] for g in grupos], regional=True,inscritos_associacoes=tamanhos)
        self.assertNotIn(grupos[0][2], classificados)
        self.assertIn(grupos[8][2], classificados)
        nacionais = [classificados[i:i+4] for i in range(0,24,4)]
        self.assertEqual(len(regras.simon_bolivar(nacionais,[g[2] for g in nacionais],regional=False)),16)
        with self.assertRaises(ValueError):
            regras.simon_bolivar(nacionais, classificados[:6], regional=False)

    def test_chile_dois_grupos_reais(self):
        campo = self.ids('chile',339)
        norte,sul = campo[:7],campo[7:]
        for vencedor in (norte[3],sul[3]):
            pos = regras.segunda_chile(norte,sul,vencedor)
            self.assertIn(vencedor,pos['titulo'])
            self.assertEqual(set(pos['titulo'] + pos['permanencia']),set(campo))
        with self.assertRaises(ValueError):
            regras.segunda_chile(norte,sul,norte[6])
        elite = list(self.mundo['chile']['67']['clubes'])
        zonais = [elite[i:i+4] for i in range(0,16,4)]
        self.assertEqual(regras.copa_liga_chile(zonais,elite),[(elite[12],elite[0]),(elite[8],elite[4])])
        self.assertEqual(regras.chile_tres(elite,elite[0],elite[1]),elite[2])
        self.assertEqual(regras.chile_tres(elite,elite[5],elite[1]),elite[5])

    def test_equador(self):
        a,b=self.ids('equador',224),self.ids('equador',341)
        self.assertEqual(regras.ligapro(a,'A')['sudamericana'],a[6:10])
        self.assertEqual(regras.ligapro(b,'B')['titulo'],b[:6])
        grupos=[list(range(i,i+6)) for i in range(1,49,6)]
        classificados=regras.ascenso_equador(grupos)
        self.assertEqual(classificados[0],[1,8,25,32])
        self.assertEqual(regras.final_equador(classificados,classificados),[1,7,13,19])
        with self.assertRaises(ValueError):
            regras.final_equador(classificados, classificados[::-1])

    def test_paraguai_e_campos_de_copas(self):
        times=self.ids('paraguai',342)
        nomes=self.mundo['paraguai']['342']['clubes']
        ordem=sorted(times,key=lambda i: (nomes[i] not in ['Deportivo Santaní','General Caballero de Mallorquín'], nomes[i]))
        rotas=regras.paraguai(ordem,list(range(1,18)),99,list(range(20,32)))
        self.assertEqual([nomes[i] for i in rotas['primera']],['Deportivo Santaní','General Caballero de Mallorquín'])
        for pais, cotas in [('paraguai',{'honor':12,'intermedia':16,'primera_b':17,'primera_c':12,'ufi':17}),
                            ('uruguai',{'primeira':16,'segunda':8,'c':4,'d':2,'ofi':10})]:
            start,campo=1,{}
            for nome,total in cotas.items():
                campo[nome]=list(range(start,start+total))
                start+=total
            self.assertEqual(len(regras.campo_copa(pais,campo)),sum(cotas.values()))
            campo[nome][0]=1
            with self.assertRaises(ValueError):
                regras.campo_copa(pais,campo)

    def test_peru(self):
        grupos = [list(range(i,i+4)) for i in (1,5,9)]
        self.assertEqual(regras.semifinais_peru(grupos,2,list(range(1,19))),[(9,1),(5,2)])
        self.assertEqual(regras.copa_peru(9,11),{'liga2':9,'liga3':11})
        with self.assertRaises(ValueError):
            regras.copa_peru(9,11,[9])
        semis=[(1,4),(2,3)]
        self.assertEqual(regras.segunda_peru(semis,[1,3],1,4,4,5,[]),[1,4])
        self.assertEqual(regras.segunda_peru(semis,[1,3],1,4,4,5,[1]),[5,4])
        with self.assertRaises(ValueError):
            regras.segunda_peru(semis,[2,3],1,4,4,5,[])

    def test_uruguai(self):
        divisao=list(range(1,13))
        self.assertEqual(regras.quartas_divisional_d(divisao),[(1,8),(2,7),(3,6),(4,5)])
        self.assertEqual(regras.divisional_d(divisao,1),{'acesso_c':1})
        self.assertEqual(regras.divisional_d(divisao,8),{'final_ida_volta':[1,8]})
        self.assertEqual(regras.divisional_d(divisao,8,8),{'acesso_c':8})
        with self.assertRaises(ValueError):
            regras.divisional_d(divisao,9)
        anual=self.ids('uruguai',227)
        a,b,c=anual[:3]
        self.assertEqual(regras.intermedio_uruguai(anual,a),
                         [[anual[i] for i in (0,3,4,7,8,11,12,15)],
                          [anual[i] for i in (1,2,5,6,9,10,13,14)]])
        self.assertEqual(regras.titulo_uruguai(a,a,anual),{'campeao':a,'vice':b})
        self.assertEqual(regras.titulo_uruguai(b,b,anual),{'final_ida_volta':[b,a]})
        self.assertEqual(regras.titulo_uruguai(a,b,anual,a),{'campeao':a,'vice':b})
        self.assertEqual(regras.titulo_uruguai(a,b,anual,b),{'final_ida_volta':[b,a]})
        self.assertEqual(regras.titulo_uruguai(b,c,anual),{'semifinal':[b,c]})
        self.assertEqual(regras.titulo_uruguai(b,c,anual,b),{'final_ida_volta':[b,a]})
        self.assertEqual(regras.titulo_uruguai(b,c,anual,b,a),{'campeao':a,'vice':b})


if __name__ == '__main__':
    unittest.main()
