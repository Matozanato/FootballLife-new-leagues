"""Regulamentos de 2026 para simulação offline e integração de inscrições e resultados."""
import argparse
import json
from random import Random

from montar_receita import BASE, EDICAO, fase_grupos, integrar, require


BLOCOS = (('AC','AM','AP','PA','RO','RR'),('DF','ES','GO','MS','MT','TO'))


def inscritos_verde(primeiras, segundas, ranking_por_uf, melhores_federacoes, confirmados, continentais):
    """Filas por critério e por UF. O organizador indica o estadual/seletiva aplicável."""
    aptos = set(confirmados) - set(continentais)
    selecionados = set()
    resultado = []
    require(len(melhores_federacoes)==2, 'Esperadas duas federações pelo RNF')
    for ufs, lider in zip(BLOCOS,melhores_federacoes):
        require(lider in ufs, 'Federação do RNF fora do bloco')
        bloco = []
        def vaga(uf, ordem):
            clube = next((c for c in ordem if c in aptos and c not in selecionados),None)
            require(clube is not None, f'Sem substituto confirmado na fila da federação {uf}')
            bloco.append(clube)
            selecionados.add(clube)
        for uf in ufs:
            vaga(uf,primeiras[uf])
        for uf in ufs:
            if uf not in ('AP','MS'):
                vaga(uf,segundas[uf])
        vaga(lider,ranking_por_uf[lider])
        resultado.append(bloco)
    return resultado


def sortear_bloco(potes, seed):
    """Cada pote da CBF traz duas duplas vinculadas; o terceiro inclui a dupla das UFs avulsas."""
    require(len(potes)==3 and all(len(p)==2 and all(len(d)==2 for d in p) for p in potes), 'Potes inválidos')
    require(len({c for p in potes for d in p for c in d})==12, 'Sorteio com clube duplicado')
    rng, grupos = Random(seed), [[],[]]
    for pote in potes:
        for dupla in rng.sample(list(pote),2):
            a,b = rng.sample(list(dupla),2)
            grupos[0].append(a)
            grupos[1].append(b)
    return grupos


def inscritos_paulista(classificacoes, aceites, rebaixados_a4):
    require(set(classificacoes)=={'A1','A2','A3','A4'},'Esperadas as classificações A1 a A4')
    times = [c for tabela in classificacoes.values() for c in tabela]
    require(len(times)==len(set(times)), 'Clube com mais de uma posição nas séries paulistas')
    aptos = set(aceites)-set(rebaixados_a4)
    return {nivel:[c for c in tabela if c in aptos][:8] for nivel,tabela in classificacoes.items()}


def vagas_paulista(ordem, escolha, ja_classificados=()):
    require(escolha in ('serie_d','copa_do_brasil') and len(ordem)>=2 and len(set(ordem))==len(ordem),'Escolha ou ordem final inválida')
    oposta = 'serie_d' if escolha=='copa_do_brasil' else 'copa_do_brasil'
    fora = set(ja_classificados)
    reservas = iter(c for c in ordem[2:] if c not in fora)
    vagas = {}
    for destino, clube in zip((escolha,oposta),ordem):
        if clube in fora:
            clube = next(reservas,None)
        require(clube is not None,'Sem substituto elegível na classificação final')
        vagas[destino]=clube
    return vagas


def acessos_bezinha(campeao, vice, semifinalistas, classificacao, vagas, desistentes=()):
    """vagas inclui desistências na A4 oficializadas antes do Conselho Técnico."""
    ordem = [campeao,vice,*semifinalistas,*classificacao]
    require(len(semifinalistas)==2 and len(set(ordem))==len(ordem) and 2<=vagas<=len(ordem),'Ordem de acesso inválida')
    saida=[c for c in ordem if c not in set(desistentes)][:vagas]
    require(len(saida)==vagas,'Sem clubes habilitados para completar os acessos')
    return saida


def trocar_campos(a4, bezinha, promovidos, rebaixados):
    """Transfere as inscrições entre divisões conservando os próprios IDs dos clubes."""
    require(len(set(a4))+len(set(bezinha))==len(set(a4)|set(bezinha))==len(a4)+len(bezinha),
            'Campos estaduais sobrepostos ou duplicados')
    require(len(set(promovidos))==len(promovidos)==len(rebaixados)==len(set(rebaixados)) and
            set(promovidos)<=set(bezinha) and set(rebaixados)<=set(a4),'Movimento estadual inválido')
    subidas=dict(zip(rebaixados,promovidos))
    quedas=dict(zip(promovidos,rebaixados))
    return [subidas.get(c,c) for c in a4], [quedas.get(c,c) for c in bezinha]


def gerar_rodadas(grupos):
    """Turno e returno por grupo, preservando um jogo por clube a cada rodada."""
    base = [list(g) for g in grupos]
    require(len(base)==4 and all(len(g)==6 for g in base),'A Bezinha 2026 requer quatro grupos de seis')
    turno=[]
    for r in range(5):
        jogos=[]
        for g in base:
            for i in range(3):
                a,b=g[i],g[-i-1]
                jogos.append((b,a) if (r+i)%2 else (a,b))
            g[:] = [g[0],g[-1],*g[1:-1]]
        turno.append(jogos)
    return turno + [[(b,a) for a,b in rodada] for rodada in turno]


class Torneio:
    def __init__(self, grupos, seed, placares=None):
        self.grupos=grupos
        self.rng=Random(seed)
        todos=[c for g in grupos for c in g]
        require(len(set(todos))==len(todos),'Clube duplicado na edição')
        self.lote={c:i for i,c in enumerate(self.rng.sample(todos,len(todos)))}
        self.tabela={c:[0]*6 for c in todos}  # pontos, vitórias, saldo, gols, -vermelhos, -amarelos
        self.partidas=[]
        self.placares = None if placares is None else {(j[1],j[3],j[4]):j[5:] for j in placares}
        if placares is not None:
            require(len(self.placares)==len(placares),'Súmula duplicada')
        self.rodada = 0
        self.penaltis = []

    def ordenar(self,clubes,*,mando_cbf=False):
        return sorted(clubes,key=lambda c:(self.tabela[c][:4 if mando_cbf else 6],self.lote[c]),reverse=True)

    def jogo(self,a,b,fase,conta=True,rodada=None):
        if self.placares is None:
            ga,gb=self.rng.randrange(5),self.rng.randrange(5)
        else:
            chave = (self.rodada if rodada is None else rodada,a,b)
            require(chave in self.placares,f'Confronto ou mando divergente da súmula: {chave}')
            ga,gb,*self.penaltis = self.placares.pop(chave)
        self.partidas.append((fase,a,b,ga,gb))
        if conta:
            for c,g,h in ((a,ga,gb),(b,gb,ga)):
                pontos=3 if g>h else int(g==h)
                atual=self.tabela[c]
                cartoes = (-int(self.rng.random()<0.1),-self.rng.randrange(5)) if self.placares is None else (0,0)
                for i,v in enumerate((pontos,int(g>h),g-h,g,*cartoes)):
                    atual[i]+=v
        return ga-gb

    def decidir(self,a,b,fase,pernas,conta=True):
        saldo=self.jogo(b,a,fase,conta)*-1 if pernas==2 else 0
        saldo+=self.jogo(a,b,fase,conta,self.rodada+pernas-1)
        if saldo==0:
            if self.placares is not None:
                require(len(self.penaltis)==2 and self.penaltis[0]!=self.penaltis[1], 'Falta desempate na súmula')
                return a if self.penaltis[0]>self.penaltis[1] else b
            return self.rng.choice((a,b))  # pênaltis diretos no modelo offline
        return a if saldo>0 else b

    def fase(self,jogos,turnos):
        fase_grupos(jogos,self.grupos,turnos)
        for i,rodada in enumerate(jogos,1):
            self.rodada = i
            for a,b in rodada:
                self.jogo(a,b,'grupos')
        return [self.ordenar(g) for g in self.grupos]

    def eliminatoria(self,clubes,nome,*,conta=True):
        ordem=self.ordenar(clubes)
        return [self.decidir(a,b,nome,2,conta) for a,b in zip(ordem[:len(ordem)//2],reversed(ordem))]


def simular(nome, grupos, jogos, seed, *, placares=None, descontos=None):
    torneio=Torneio(grupos,seed,placares)
    for clube,pontos in (descontos or {}).items():
        require(clube in torneio.tabela and pontos>=0,'Penalidade disciplinar inválida')
        torneio.tabela[clube][0]-=pontos
    classificacao=torneio.fase(jogos,1 if nome=='copa_verde' else 2)
    if nome=='copa_verde':
        regionais=[]
        for i in (0,2):
            a,b=classificacao[i:i+2]
            torneio.rodada=6
            x=torneio.decidir(a[0],b[1],'semifinal regional',1)
            y=torneio.decidir(b[0],a[1],'semifinal regional',1)
            donos=torneio.ordenar((x,y),mando_cbf=True)
            torneio.rodada=7
            regionais.append(torneio.decidir(*donos,'final regional',2))
        torneio.rodada=9
        campeao=torneio.decidir(*torneio.ordenar(regionais,mando_cbf=True),'final verde',2)
        resultado={'copa_norte':regionais[0],'copa_centro_oeste':regionais[1],'copa_verde':campeao,'copa_do_brasil_fase_3':regionais}
    else:
        if nome=='copa_paulista':
            lideres=torneio.ordenar([g[0] for g in classificacao])
            torneio.rodada=7
            play_in=torneio.eliminatoria([c for g in classificacao for c in g[1:3]],'play-in',conta=False)
            torneio.rodada=9
            quartas=[torneio.decidir(a,b,'quartas',2) for a,b in zip(lideres,reversed(torneio.ordenar(play_in)))]
        else:
            require(nome=='bezinha','Competição desconhecida')
            torneio.rodada=11
            oitavas=torneio.eliminatoria([c for g in classificacao for c in g[:4]],'oitavas')
            torneio.rodada=13
            quartas=torneio.eliminatoria(oitavas,'quartas')
        torneio.rodada+=2
        finalistas=torneio.eliminatoria(quartas,'semi')
        torneio.rodada+=2
        campeao=torneio.decidir(*torneio.ordenar(finalistas),'final',2)
        vice=next(c for c in finalistas if c!=campeao)
        resultado={'campeao':campeao,'vice':vice}
        if nome=='bezinha':
            resultado['acesso_a4']=[campeao,vice]
    require(not torneio.placares,'Restaram súmulas sem confronto no replay')
    return resultado, torneio.partidas


if __name__=='__main__':
    cli=argparse.ArgumentParser(description='Simula o formato de 2026 em três cenários de placares por padrão.')
    cli.add_argument('--sementes',type=int,nargs='+',default=[2026,2027,2028])
    args=cli.parse_args()
    _, nativos = integrar(BASE.read_bytes())
    for seed in args.sementes:
        for nome, dados in EDICAO.items():
            grupos = dados if nome=='bezinha' else nativos[nome]['grupos']
            jogos = gerar_rodadas(grupos) if nome=='bezinha' else dados
            resultado, partidas = simular(nome,grupos,jogos,seed)
            print(json.dumps({'semente':seed,'competicao':nome,'partidas':len(partidas),**resultado},ensure_ascii=False))
