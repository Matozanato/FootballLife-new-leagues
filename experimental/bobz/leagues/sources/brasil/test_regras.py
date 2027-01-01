from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest

from ler_titulos import auditar
from montar_receita import BASE, DIR, EDICAO, integrar, montar
from regulamentos import (BLOCOS, acessos_bezinha, gerar_rodadas, inscritos_paulista, inscritos_verde,
                          simular, sortear_bloco, trocar_campos, vagas_paulista)


class RegrasBrasil(unittest.TestCase):
    def setUp(self):
        self.base=BASE.read_bytes()
        _,self.dados=integrar(self.base)

    def test_grade_nativa(self):
        nova,casos=integrar(self.base)
        self.assertEqual({n:v['jogos'] for n,v in casos.items()},{'copa_verde':60,'copa_paulista':48})
        self.assertEqual(integrar(nova)[0],nova)
        alteradas=[(a,b) for a,b in zip(self.base.splitlines(),nova.splitlines()) if a!=b]
        self.assertEqual(len(alteradas),2)
        self.assertTrue(all(b.startswith(b'xline fl26_swiss_brgrid ') for a,b in alteradas))
        self.assertIn([73413,76468],EDICAO['copa_verde'][0])
        self.assertIn([76868,76857],EDICAO['copa_paulista'][0])
        self.assertIn([76857,76868],EDICAO['copa_paulista'][5])
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'bancada'
            montar(BASE,out,'copa_do_brasil')
            mundo=(out/'modules/fl26world.txt').read_bytes()
            self.assertEqual(mundo,(out/'livecpk/_FL26Brasil/fl26world.txt').read_bytes())
            self.assertIn(b'1015 72 390',mundo)
            self.assertIn(b'1015 72 1 1011',mundo)
            self.assertEqual(integrar(mundo,'serie_d')[0],nova)
            with self.assertRaises(ValueError): montar(BASE,out)
        self.assertEqual(self.base,BASE.read_bytes())

    def test_inscricoes_e_escolha_paulista(self):
        ligas={d:[f'{d}-{i}' for i in range(12)] for d in ('A1','A2','A3','A4')}
        aceita={c for t in ligas.values() for c in t}-{'A3-0','A3-1','A4-0','A4-1','A4-2','A4-3','A4-4'}
        campo=inscritos_paulista(ligas,aceita,{'A4-10','A4-11'})
        self.assertEqual(campo['A3'],ligas['A3'][2:10]); self.assertEqual(campo['A4'],ligas['A4'][5:10])
        self.assertEqual(vagas_paulista([1,2,3,4],'serie_d',{1}),{'serie_d':3,'copa_do_brasil':2})
        self.assertEqual(vagas_paulista([1,2,3,4],'copa_do_brasil',{1,2}),{'serie_d':4,'copa_do_brasil':3})

    def test_abertura_2027_e_sumulas_2026(self):
        from ordem2 import receita_abertura
        receita,regionais=receita_abertura(self.base)
        self.assertEqual(receita_abertura(receita)[0],receita)
        sumulas=json.loads((DIR/'resultados_oficiais_2026.json').read_text('utf8'))
        for torneio,placares in sumulas.items():
            kwargs={'placares':placares,'descontos':{76860:10} if torneio=='copa_paulista' else {}}
            fim,jogos=simular(torneio,regionais[torneio]['grupos'],EDICAO[torneio],2026,**kwargs)
            self.assertEqual(len(jogos),70)
            if torneio=='copa_paulista':
                self.assertEqual((fim['campeao'],fim['vice']),(76861,76871))
                with self.assertRaises(ValueError):
                    simular(torneio,regionais[torneio]['grupos'],EDICAO[torneio],2026,placares=placares)
            else:
                self.assertEqual(fim['copa_do_brasil_fase_3'],[73413,73399])

    def test_regionalizacao_e_suplencia(self):
        todas=sum((list(g) for g in BLOCOS),[])
        ordem={uf:[f'{uf}-{i}' for i in range(1,6)] for uf in todas}
        rnc={uf:list(reversed(times)) for uf,times in ordem.items()}
        aceita={c for t in ordem.values() for c in t}-{'GO-1'}
        blocos=inscritos_verde(ordem,ordem,rnc,['PA','GO'],aceita,{'AC-2','PA-5'})
        self.assertEqual([len(set(b)) for b in blocos],[12,12])
        self.assertIn('PA-4',blocos[0]);self.assertIn('GO-5',blocos[1]);self.assertNotIn('GO-1',blocos[1])
        with self.assertRaises(ValueError): inscritos_verde(ordem,ordem,rnc,['PA','GO'],set(),set())
        potes=[[['a1','a2'],['b1','b2']],[['c1','c2'],['d1','d2']],[['e1','e2'],['f','g']]]
        for seed in range(8):
            grupos=sortear_bloco(potes,seed)
            self.assertEqual([len(g) for g in grupos],[6,6])
            for p in potes:
                for dupla in p:
                    self.assertEqual(len(set(dupla)&set(grupos[0])),1)

    def test_tres_edicoes_com_movimentacao(self):
        grupos=EDICAO['bezinha'];a4=[f'A4-{i}' for i in range(16)]
        for seed in range(2026,2029):
            for nome in ('copa_verde','copa_paulista'):
                res,jogos=simular(nome,self.dados[nome]['grupos'],EDICAO[nome],seed)
                self.assertEqual(len(jogos),70)
                if nome=='copa_verde':
                    self.assertIn(res['copa_verde'],res['copa_do_brasil_fase_3'])
                    self.assertIn(res['copa_norte'],sum(self.dados[nome]['grupos'][:2],[]))
                    self.assertIn(res['copa_centro_oeste'],sum(self.dados[nome]['grupos'][2:],[]))
                else:
                    self.assertEqual(Counter(j[0] for j in jogos),{'grupos':48,'play-in':8,'quartas':8,'semi':4,'final':2})
            res,jogos=simular('bezinha',grupos,gerar_rodadas(grupos),seed)
            self.assertEqual(Counter(j[0] for j in jogos),{'grupos':120,'oitavas':16,'quartas':8,'semi':4,'final':2})
            participantes=sum(grupos,[])
            a4,renovado=trocar_campos(a4,participantes,res['acesso_a4'],a4[-2:])
            self.assertFalse(set(a4)&set(renovado));self.assertEqual(len(a4),16);self.assertEqual(len(renovado),24)
            grupos=[renovado[i:i+6] for i in range(0,24,6)]
        self.assertEqual(acessos_bezinha(1,2,[3,4],[5,6],3,[2]),[1,3,4])

    def test_checkpoint_regional(self):
        # Dados mínimos das finais + semifinal e grupos completos de uma edição simétrica.
        g=self.dados['copa_verde']['grupos'];a,b,c,d=[p[0] for p in g]
        def jogo(h,v,kind,id,score,date):
            return {'id':id,'tipo_de_fase':kind,'mandante':h,'visitante':v,'jogada':True,'gols_90':score,
                    'gols_prorrogacao':[0,0],'penaltis':[0,0],'data':date}
        copa=[jogo(t[0],u[1],51,i,[1,0],'2026-05-05') for i,(t,u) in enumerate(((g[0],g[1]),(g[1],g[0]),(g[2],g[3]),(g[3],g[2])))]
        for x,y in [(a,b),(c,d)]:
            copa+=[jogo(x,y,52,20,[1,0],'2026-05-12'),jogo(y,x,52,21,[0,0],'2026-05-19')]
        copa += [jogo(a,c,53,30,[0,2],'2026-06-03'),jogo(c,a,53,31,[1,1],'2026-06-07')]
        grupos=[jogo(h,v,4,i,[1,0],'2026-04-01') for r in EDICAO['copa_verde'] for i,(h,v) in enumerate(r)]
        dct={'1017':{'2026':{'confrontos':copa}},'1020':{'2026':{'confrontos':grupos}}}
        self.assertEqual(auditar(dct,2026,g)['copa_verde'],c)
        copa[-1]['jogada']=False
        with self.assertRaises(ValueError):auditar(dct,2026,g)


if __name__=='__main__':
    unittest.main()
