import json
from copy import deepcopy
import random
from fractions import Fraction
import unittest

import abertura
import acesso_peru
import apf_carreira
import copa_paraguai
import peru
import promedio_apf
from expandir import cid, grupos_por_classificacao, load, regulamentos_pareados, table_dir, u32


class Abertura(unittest.TestCase):
    def test_cartelas_paraguaias(self):
        campo, grade, _, _ = apf_carreira.calendario(True)
        self.assertEqual((len(campo), grade[2], grade[3]), (11,22,110))
        self.assertTrue({73537,73540} <= set(campo))
        self.assertFalse({78720,77725,77726} & set(campo))
        self.assertEqual(apf_carreira.apurar()['coeficiente_do_suspenso'],'9/22')
        copa=copa_paraguai.apurar()
        self.assertEqual((copa['inscritos'],copa['jogos'],copa['terceiro']), (74,78,'Libertad'))
        self.assertEqual(copa['triangulares'][1][:2],['Naciones Unidas','10 de Julio'])
        self.assertIsNone(copa['campeao'])
        for i,clube in enumerate(copa['finalistas']):
            hipotese=deepcopy(copa_paraguai.EDICAO)
            hipotese['partidas']['final'][0][2:4]=[1,None] if i==0 else [None,1]
            self.assertIsNone(copa_paraguai.apurar(hipotese)['campeao'])
            hipotese['partidas']['final'][0][2:4]=[1-i,i]
            self.assertEqual(copa_paraguai.apurar(hipotese)['campeao'],clube)
        hipotese=deepcopy(copa_paraguai.EDICAO)
        hipotese['partidas']['oitavas'][0][2]=None
        with self.assertRaisesRegex(ValueError,'Partida pendente'):
            copa_paraguai.apurar(hipotese)

    def test_triangular_paraguai_partida_pendente_e_ato(self):
        grupo=copa_paraguai.TRIANGULARES[1]
        jogos=deepcopy([j for j in copa_paraguai.EDICAO['partidas']['abertura'] if set(j[:2])<=set(grupo)])
        oficiais = [j for j in jogos if j[-1]]
        self.assertEqual(len(oficiais),2)
        self.assertEqual(copa_paraguai.triangular(grupo,jogos),list(grupo))
        partida = oficiais[0]
        placar = partida[2:4]
        for ato in (False,True):
            partida[2:4]=[None,None]
            partida[-1]=ato
            with self.subTest(ato=ato), self.assertRaisesRegex(ValueError,'Partida pendente no triangular'):
                copa_paraguai.triangular(grupo,jogos)
        partida[2:4]=placar
        for jogo in oficiais:
            jogo[2:4]=jogo[2:4][::-1]
        self.assertEqual(copa_paraguai.triangular(grupo,jogos)[0],grupo[2])
        for jogo in jogos:
            jogo[2:4]=[1,1]
            jogo[-1]=False
        with self.assertRaisesRegex(ValueError,'Desempate do triangular pendente'):
            copa_paraguai.triangular(grupo,jogos)

    def test_titularidade_dos_grupos_que_recebem_classificados(self):
        ligas={17408:{'cid':818,'clubs':28},21504:{'cid':818,'clubs':18}}
        linhas=[]
        for r,config in ligas.items():
            linhas.extend([f'lphase {r} {r+1024} 2',f'xline fl26_swiss_brregional {r} {r+1024} 2026 2 0 0 0 0',
                           f'xline fl26_swiss_brgrid {r} {config["clubs"]} 11 10'])
        chaves=[256*z+i for z in range(3) for i in range(1,7)]
        pool='xline fl26_swiss_brstate_pool 17408 21504 205 17 2026 '+' '.join(map(str,chaves))
        self.assertEqual(set(regulamentos_pareados(ligas,linhas+[pool]).values()),{818})
        for incorreta in ([],[pool,pool],[pool.replace(' 205 ',' 366 ')],[pool.replace(' 518',' 517')]):
            with self.assertRaises(ValueError):
                regulamentos_pareados(ligas,linhas+incorreta)
        eq=['xline fl26_swiss_brstate_pool 224 7168 255 10 2026 1 2 3 4 5 6',
            'lphase 224 7168 5','xline fl26_swiss_brgrid 7168 774 10 30']
        self.assertEqual(grupos_por_classificacao({224:{'cid':227}},eq),{7168:(224,6)})
        with self.assertRaises(ValueError):
            grupos_por_classificacao({224:{'cid':227}},eq[:2])

    def test_promedio_apf_reingresso_e_desempate(self):
        def campeonato(ano,ids,placar):
            return {'ano':ano,'inscritos':ids,'jogos_previstos_por_clube':len(ids)-1,'ajustes':{},
                    'jogos':[[a,b,*placar] for i,a in enumerate(ids) for b in ids[i+1:]]}
        anos=[campeonato(2024,[3,4,1],(1,0)),campeonato(2025,[1,2,3],(1,0)),
              campeonato(2026,[1,3,4],(1,0))]
        ordem,coef=promedio_apf.apurar(anos)
        self.assertEqual(ordem,[1,3,4])
        self.assertEqual(coef,{1:Fraction(2),3:Fraction(3,2),4:Fraction(0)})
        ano=campeonato(2026,[11,12],(0,0))
        with self.assertRaisesRegex(ValueError,'jogo_extra'):
            promedio_apf.apurar([ano])
        self.assertEqual(promedio_apf.apurar([ano],[{'tipo':'jogo_extra','ordem':[12,11]}])[0],[12,11])
        ano=campeonato(2026,[11,12,13],(0,0))
        with self.assertRaisesRegex(ValueError,'sorteio'):
            promedio_apf.apurar([ano])
        self.assertEqual(promedio_apf.apurar([ano],[{'tipo':'sorteio','ordem':[12,13,11]}])[0],[12,13,11])

    def test_paraguai_uruguai(self):
        base=next((abertura.PROJECT/'entregas').glob('Ordem 1*'))
        db=table_dir(base/'SiderAddons/livecpk/_FL26Brasil')
        antes=load(db/'CompetitionEntry.bin')
        depois=abertura.projetar_entradas(antes)
        self.assertEqual(len(depois),len(antes)+1)
        for a,b in zip(antes,depois):
            self.assertEqual(a[4:],b[4:])
            if a!=b:
                self.assertIn(cid(a,8,11),(229,230,231,234,235))
        campos={c:{u32(r,0) for r in depois if cid(r,8,11)==c} for c in (229,230,231,234,235)}
        self.assertEqual(len(campos[229]|campos[230]|campos[231]),46)
        self.assertEqual(len(campos[234]|campos[235]),30)
        self.assertTrue({73516,73518}<=campos[229])
        self.assertTrue({73505,73509,73527,73531,77724}<=campos[230])
        self.assertTrue({73512,73517,73526,77725,77726}<=campos[231])
        self.assertTrue({73590,73591}<=campos[234])
        self.assertTrue({73579,73581}<=campos[235])
        with self.assertRaises(ValueError):
            abertura.projetar_entradas(depois)


class Peru(unittest.TestCase):
    def test_oito_desfechos_da_liga2(self):
        a=acesso_peru
        base=next((abertura.PROJECT/'entregas').glob('Ordem 1*'))
        db=table_dir(base/'SiderAddons/livecpk/_FL26Brasil')
        registros=load(db/'CompetitionEntry.bin')
        def serie(m,v,vence_m):
            return {'jogos':[[m,v,0,0],[v,m,0,0]],'penaltis':[3,5] if vence_m else [5,3]}
        for primeiro in (True,False):
            for repe in (True,False):
                for vice in (True,False):
                    finalista=a.USMP if primeiro else a.ADA
                    rival=a.UNION if repe else a.MANNUCCI
                    placares={'final':serie(a.ADA,a.USMP,primeiro),'repescagem':serie(a.UNION,a.MANNUCCI,repe),
                              'vice':{'jogo':[finalista,rival,1,1],'penaltis':[4,3] if vice else [3,4]}}
                    subiram=a.classificar(placares)
                    self.assertEqual(subiram,(a.ADA if primeiro else a.USMP,finalista if vice else rival))
                    prox=a.atualizar(registros,subiram)
                    self.assertEqual(a.atualizar(prox,subiram),prox)
                    self.assertEqual(sum(x!=y for x,y in zip(prox,registros,strict=True)),4)
                    campos={c:{u32(r,0) for r in prox if cid(r,8,11)==c} for c in (232,233)}
                    self.assertTrue(set(subiram)<=campos[232] and {a.UTC,a.CAJAMARCA}<=campos[233])
                    self.assertTrue(campos[232].isdisjoint(campos[233]))

    def test_grade(self):
        rodadas=peru.confrontos()
        self.assertIn((2287,73550),rodadas[17])
        self.assertEqual(len({par for r in rodadas for par in r}),306)
        original=b'xline fl26_swiss_br_dates 67 2 110 200 67 1 55\r\n'
        nova,grade=peru.receita(original)
        self.assertEqual(peru.receita(nova),(nova,grade))
        self.assertEqual(grade[:4],[226,786,34,306])

    def test_tabelas_publicadas_e_semifinal_agendada(self):
        oficial=json.loads((peru.DIR/'peru_tabelas_2026.json').read_bytes())
        divergencias=[]
        for fase,n in [('apertura',17),('clausura',17),('anual',34)]:
            linhas=oficial[fase]
            self.assertEqual({r[0] for r in linhas},set(peru.DADOS['ids'].values()))
            for t,j,v,e,d,gc,gs,pts,sg in linhas:
                self.assertEqual((j,v+e+d),(n,n))
                if gc-gs!=sg:
                    divergencias.append([fase,t,gc-gs,sg])
        self.assertEqual(divergencias,[['clausura',73554,-22,-19]])
        acumulada=[r[0] for r in oficial['anual']]
        self.assertEqual(peru.chaves(oficial['apertura'][0][0],oficial['clausura'][0][0],acumulada),
                         ('titulo',[(73550,2215)],[2287]))
        self.assertEqual(acumulada[-2:],[73554,73558])

    def test_modalidades_de_playoff(self):
        anual=list(range(1,19))
        for a,c,esperado in [(1,1,('vice',[(4,3)],[2])),(1,2,('titulo',[],[1,2])),
                              (10,18,('titulo',[],[1,2])),(4,7,('titulo',[(7,1),(4,2)],[])),
                              (2,8,('titulo',[(8,1)],[2])),(3,12,('titulo',[(3,2)],[1]))]:
            self.assertEqual(peru.chaves(a,c,anual),esperado)

    def test_anual_e_turno_com_empate(self):
        campo=[1,2,3]
        jogos=[[1,2,1,0],[2,3,1,0],[3,1,1,0]]
        self.assertEqual(peru.tabela(campo,jogos,{},dict.fromkeys(campo,0),[[3,1,2]],anual=True),[3,1,2])
        self.assertEqual(peru.tabela(campo,jogos,{2:-2},{1:1,2:0,3:2},[],anual=False),[1,3,2])
        with self.assertRaises(ValueError):
            peru.tabela(campo,jogos,{},dict.fromkeys(campo,0),[],anual=True)
        with self.assertRaises(ValueError):
            peru.duelo({'jogos':[[1,2,1,0],[2,1,1,0]]},(1,2))
        self.assertEqual(peru.duelo({'jogos':[[1,2,1,0],[2,1,1,0]],'penaltis':[5,3]},(1,2)),(2,1))

    def test_tres_viradas(self):
        inscritos=list(peru.DADOS['ids'].values())
        reserva=[73561,73569,73571,73572]
        rodadas=peru.confrontos()
        for ano in range(2027,2030):
            rng=random.Random(ano)
            mapa=dict(zip(peru.DADOS['ids'].values(),inscritos,strict=True))
            etapas=[]
            for metade in (rodadas[:17],rodadas[17:]):
                jogos=[[mapa[m],mapa[v],rng.randrange(5),rng.randrange(4)] for rodada in metade for m,v in rodada]
                ordem=inscritos.copy()
                rng.shuffle(ordem)
                etapas.append({'jogos':jogos,'disciplina':dict(zip(ordem,range(18))),
                               'ajustes':{},'sorteio':[]})
            turns=peru.tabelas(inscritos,etapas)
            disciplina={t:sum(e['disciplina'][t] for e in etapas) for t in inscritos}
            anual=peru.tabela(inscritos,etapas[0]['jogos']+etapas[1]['jogos'],{},disciplina,[],anual=True)
            _,chaves,diretos=peru.chaves(turns[0][0],turns[1][0],anual)
            def duelo(par):
                a,b=par
                return {'jogos':[[a,b,1,0],[b,a,0,0]]}
            confronto=sorted([*diretos,*(a for a,_ in chaves)],key=anual.index,reverse=True)
            res=peru.fechar(inscritos,etapas,[],list(map(duelo,chaves)),duelo(confronto))
            jogos=etapas[0]['jogos']+etapas[1]['jogos']
            self.assertEqual(res,peru.fechar(inscritos,etapas,[],list(map(duelo,chaves)),duelo(confronto),
                                             ajustes_anuais={},jogos_anuais=list(reversed(jogos))))
            with self.assertRaises(ValueError):
                peru.fechar(inscritos,etapas,[],[],None,jogos_anuais=jogos[:-1])
            self.assertEqual(res['descensos'],anual[-2:])
            self.assertEqual(len(set(res['libertadores']+res['sul_americana'])),8)
            self.assertEqual(set(res['ordem_final']),set(inscritos))
            inscritos=[t for t in inscritos if t not in res['descensos']]+reserva[:2]
            reserva=reserva[2:]+res['descensos']
            self.assertEqual(len(set(inscritos)),18)
            self.assertTrue(set(inscritos).isdisjoint(reserva))


if __name__=='__main__':
    unittest.main()
