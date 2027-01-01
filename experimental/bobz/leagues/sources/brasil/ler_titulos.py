"""Lê os títulos da Norte/Centro-Oeste e os desvios do REC em um checkpoint de partidas do projeto."""
import argparse
import json
from pathlib import Path
from itertools import combinations

from montar_receita import BASE, integrar, require


def auditar(dados, ano, grupos):
    copa = dados['1017'][str(ano)]['confrontos']
    grupos_jogados = dados['1020'][str(ano)]['confrontos']
    require(len(grupos)==4 and all(len(g)==6 for g in grupos), 'Quatro grupos de seis esperados')
    require(len(set.union(*(set(g) for g in grupos)))==24, 'Campos regionais duplicados')
    require(len(grupos_jogados)==60 and all(j['jogada'] for j in grupos_jogados), 'Grupos ainda incompletos')
    jogos_esperados={frozenset(par) for grupo in grupos for par in combinations(grupo,2)}
    jogos_lidos={frozenset((j['mandante'],j['visitante'])) for j in grupos_jogados}
    require(jogos_esperados==jogos_lidos, 'Os confrontos dos grupos não correspondem à edição do save')
    blocos = [set(grupos[0]+grupos[1]),set(grupos[2]+grupos[3])]
    def fase(kind,tamanho):
        jogos=[j for j in copa if j['tipo_de_fase']==kind]
        require(len(jogos)==tamanho and all(j['jogada'] for j in jogos),f'Fase {kind} incompleta')
        return jogos
    semis=fase(51,4)
    finais_regionais=fase(52,4)
    final_verde=fase(53,2)
    def vencedor(duelo):
        jogos=sorted(duelo,key=lambda j:j['data'])
        require(len(jogos) in (1,2), 'Número de jogos inválido para o confronto')
        a,b=jogos[0]['mandante'],jogos[0]['visitante']
        require(len(jogos)==1 or (jogos[1]['mandante'],jogos[1]['visitante'])==(b,a),'Retorno sem inversão de mando')
        saldo=0
        for i,j in enumerate(jogos):
            for coluna in ('gols_90','gols_prorrogacao'):
                h,v=j[coluna]
                saldo += (h-v) * (1 if i==0 else -1)
        if not saldo:
            home,away=jogos[-1]['penaltis']
            saldo=(home-away) * (1 if len(jogos)==1 else -1)
        require(saldo!=0,'Desempate da final ausente')
        return a if saldo>0 else b
    campeoes=[]
    for bloco in blocos:
        jogos=[j for j in finais_regionais if {j['mandante'],j['visitante']} <= bloco]
        anteriores=[j for j in semis if {j['mandante'],j['visitante']} <= bloco]
        require(len(anteriores)==2 and len({c for j in anteriores for c in (j['mandante'],j['visitante'])})==4,
                'Semifinalistas regionais ausentes ou duplicados')
        classificados={vencedor([j]) for j in anteriores}
        require(len(jogos)==2 and {jogos[0]['mandante'],jogos[0]['visitante']}==classificados,
                'Final regional divergente dos vencedores das semifinais')
        campeoes.append(vencedor(jogos))
    require(set(campeoes)=={final_verde[0]['mandante'],final_verde[0]['visitante']}, 'Finalistas divergentes dos campeões regionais')
    return {'ano':ano,'copa_norte':campeoes[0],'copa_centro_oeste':campeoes[1],
            'copa_verde':vencedor(final_verde),'vagas_previstas_copa_do_brasil_fase_3':campeoes,
            'jogos_com_gol_na_prorrogacao': [j['id'] for j in [*semis,*finais_regionais,*final_verde] if any(j['gols_prorrogacao'])]}


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('checkpoint',type=Path)
    cli.add_argument('--ano',default=2026,type=int)
    cli.add_argument('--grupos',type=Path,help='JSON com A/B Norte e A/B Centro-Oeste desta carreira')
    args=cli.parse_args()
    if args.ano!=2026 and args.grupos is None:
        cli.error('Forneça os quatro grupos renovados da edição solicitada')
    grupos=json.loads(args.grupos.read_bytes()) if args.grupos else integrar(BASE.read_bytes())[1]['copa_verde']['grupos']
    print(json.dumps(auditar(json.loads(args.checkpoint.read_bytes()),args.ano,grupos),ensure_ascii=False,indent=2))
