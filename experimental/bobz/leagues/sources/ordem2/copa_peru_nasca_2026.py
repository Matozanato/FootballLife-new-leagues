"""Confere a vaga de Acarí e o sorteio publicado da Provincial de Nasca."""
import argparse
from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path

from abertura import check

RID_NASCA,RID_ACARI,RID_PROVINCIAL=63074,63075,63076
FONTES_ACARI=[
    'https://atvdeportesica.blogspot.com/2026/03/resultados-de-la-copa-peru-en-la_9.html',
    'https://atvdeportesica.blogspot.com/2026/03/resultados-de-la-copa-peru-en-la_7.html',
    'https://atvdeportesica.blogspot.com/2026/03/resultados-de-la-copa-peru-en-la_87.html',
    'https://atvdeportesica.blogspot.com/2026/03/resultados-de-la-copa-peru-en-la_30.html',
    'https://atvdeportesica.blogspot.com/2026/04/resultados-de-la-copa-peru-en-la_70.html',
]

ACARI = (
    ('2026-03-08','Barranca','Juventud Progreso',3,1),
    ('2026-03-08','Coopaschal','Defensor Acarí',1,1),
    ('2026-03-15','Barranca','Coopaschal',0,3),
    ('2026-03-15','Defensor Acarí','Quinta Cuadra',7,2),
    ('2026-03-22','Quinta Cuadra','Juventud Progreso',0,4),
    ('2026-03-22','Barranca','Defensor Acarí',2,0),
    ('2026-03-29','Quinta Cuadra','Barranca',0,2),
    ('2026-03-29','Juventud Progreso','Coopaschal',2,2),
    ('2026-04-05','Quinta Cuadra','Coopaschal',1,3),
    ('2026-04-05','Juventud Progreso','Defensor Acarí',0,3),
)


def pontos(a,b):
    return 3 if a>b else int(a==b)


def classificar(jogos,n):
    quadro=defaultdict(lambda:[0,0,0,0])
    pares=set()
    for _,a,b,x,y in jogos:
        par=frozenset((a,b))
        check(len(par)==2 and par not in pares, 'Mando distrital repetido')
        pares.add(par)
        for time,gols,sofridos in ((a,x,y),(b,y,x)):
            linha=quadro[time]
            linha[0]+=pontos(gols,sofridos)
            linha[1]+=gols-sofridos
            linha[2]+=gols
            linha[3]+=1
    check(len(quadro)==n and len(pares)==n*(n-1)//2 and all(r[3]==n-1 for r in quadro.values()),
          'Campo distrital incompleto')
    return sorted(quadro.items(),key=lambda kv:kv[1],reverse=True)


def pares(jogos):
    n=len(jogos)//2
    check(len(jogos)==2*n, 'Série incompleta em Nasca')
    for ida,volta in zip(jogos[:n],jogos[n:],strict=True):
        _,a,b,x,y=ida
        _,visitante,mandante,h,v=volta
        check((a,b)==(mandante,visitante) and ida[0]<volta[0], 'Volta incompatível em Nasca')
        yield (a,b), ((pontos(x,y)+pontos(v,h),x+v-y-h,x+v),
                      (pontos(y,x)+pontos(h,v),y+h-x-v,y+h))


def avancar(jogos, decidir=None):
    vencedores,restantes=[],[]
    for (a,b), (x,y) in pares(jogos):
        if x[:2]==y[:2]:
            check(decidir in (a,b), 'O empate agregado precisa de uma decisão registrada ou simulada')
            i=int(decidir==b)
        else:
            i=int(y[:2]>x[:2])
        campo=(a,b)
        vencedores.append(campo[i])
        restantes.append(((x,y)[1-i],campo[1-i]))
    return vencedores,restantes


def abrir(provincial, distrito, vagas):
    inscricao=[r[0] for r in provincial['campo']]
    campo=inscricao.copy()
    posicoes=sorted((r[3],i) for i,r in enumerate(provincial['campo']) if r[2]==distrito)
    check(len(vagas)==len(posicoes), 'Tamanho divergente da vaga distrital')
    for (_,i),nome in zip(posicoes,vagas,strict=True):
        campo[i]=nome
    check(len(set(campo))==11 and len(inscricao)==11, 'Campo provincial de Nasca inválido')
    return campo


def jogos_nasca(nasca):
    provisoria=nasca['ensaio_sintetico']
    for rodada in nasca['rodadas']:
        jogos=[]
        for i,(_,a,b,x,y) in enumerate(rodada['jogos']):
            if x is None:
                check(y is None and rodada['rodada']==provisoria['rodada'], 'Falta placar distrital')
                x,y=provisoria['placares_na_ordem_dos_cinco_jogos'][i]
            jogos.append((rodada['data_referencia'],a,b,x,y))
        yield tuple(jogos)


def conferir(d,nasca=None):
    acari=classificar(ACARI,5)
    check([r[1][0] for r in acari]==[9,8,7,4,0], 'Tabela de Acarí divergente')
    historico=abrir(d,'Acarí',[acari[0][0]])
    mudanca=list(ACARI)
    mudanca[0]=(*mudanca[0][:3],0,1)
    alternativo=abrir(d,'Acarí',[classificar(mudanca,5)[0][0]])
    check([(a,b) for a,b in zip(historico,alternativo,strict=True) if a!=b]==[('Barranca','Coopaschal')],
          'A vaga distrital alterou outro clube em Nasca')
    f=d['fases']
    quartas={t for jogo in f['quartas'] for t in jogo[1:3]}
    for vencedor in ('Municipal','Lucumillo'):
        vagas,derrotados=avancar(f['inicial'],vencedor)
        crit=sorted(derrotados,reverse=True)
        check(crit[1][0]>crit[2][0] and set(vagas+[t for _,t in crit[:2]]+['Esperanza'])==quartas,
              'O corte projetado não reproduz o sorteio das quartas')
    vagantes,_=avancar(f['quartas'])
    check(set(vagantes)=={t for jogo in f['semifinais'] for t in jogo[1:3]}, 'Campo das semifinais diverge')
    semifinalistas,_=avancar(f['semifinais'])
    _,a,b,x,y,=f['final'][0]
    check(set(semifinalistas)=={a,b} and x>y and [a,b]==d['vagas_departamentais'], 'Vagas de Ica divergentes')
    resultado = {'jogos_distritais_acari':len(ACARI),'classificacao_acari':acari,'abertura_historica':historico,
            'abertura_alternativa':alternativo,'jogos_provinciais':sum(map(len,f.values())),
            'alternativas_na_primeira_fase':['Municipal','Lucumillo'],
            'classificados_para_ica':[a,b]}
    if nasca is not None:
        provisoria=nasca['ensaio_sintetico']
        jogos=[j for rodada in jogos_nasca(nasca) for j in rodada]
        tabela=classificar(jogos,11)
        nomes={r[1]:r[0] for r in d['campo'] if r[2]=='Nasca'}
        vagas=[nomes[t] for t,_ in tabela[:2]]
        check(vagas==['Santa Fe','Cantayo'] and {t for t,_ in tabela[-2:]}=={'Vasco de Gama','Sporting Cristal'},
              'A projeção distrital contradiz as vagas ou os descensos de Nasca')
        i,=[i for i,j in enumerate(jogos) if set(j[1:3])==nomes.keys()]
        dia,a,b,x,y=jogos[i]
        jogos[i]=(dia,a,b,y,x)
        vagas_alternativas=[nomes[t] for t,_ in classificar(jogos,11)[:2]]
        check(vagas_alternativas==vagas[::-1], 'As duas vagas de Nasca devem trocar de posição')
        resultado['distrital_nasca']={
            'jogos':len(jogos),'placares_projetados':len(provisoria['placares_na_ordem_dos_cinco_jogos']),
            'vagas':vagas,'abertura_alternativa':abrir(d,'Nasca',vagas_alternativas)}
    return resultado


def edicao(provincial,distrital):
    conferir(provincial,distrital)
    assuntos={r[0]:(r[1],r[2]) for r in provincial['campo']}
    novas={}
    chaves={'Santa Fe':79933,'Municipal':79926}
    ids=iter(range(80380,80410))
    for chave,(nome,cidade) in assuntos.items():
        if chave not in chaves:
            chaves[chave]=next(ids)
            novas[chaves[chave]]=(nome,cidade)
    def cadastro(nome,cidade):
        existente=next((k for k,(n,_) in assuntos.items() if n==nome),nome)
        if existente not in chaves:
            chaves[existente]=next(ids)
            novas[chaves[existente]]=(nome,cidade)
        return chaves[existente]

    a=classificar(ACARI,5)
    campo_acari=[cadastro(n,'Acarí') for n,_ in a]
    nasca=list(jogos_nasca(distrital))
    campo_nasca=[cadastro(n,'Nasca') for n,_ in classificar([j for r in nasca for j in r],11)]
    campo_prov=[chaves[k] for k in (
        'Santa Fe','Municipal','Mayta','Olaya','Coyungo','La Legua','Lucumillo','Madero','Barranca','Esperanza','Cantayo')]
    def rodadas(ordem):
        n=5 if ordem==RID_ACARI else 11
        if n==5:
            jogos=[ACARI[i:i+2] for i in range(0,len(ACARI),2)]
            nomes={nome:tid for (nome,_),tid in zip(a,campo_acari,strict=True)}
        else:
            jogos=nasca
            nomes={n:cadastro(n,'Nasca') for _,n,_,_,_,_,_ in distrital['classificacao_publicada']}
        return tuple(tuple((d,nomes[x],nomes[y],gx,gy) for d,x,y,gx,gy in r) for r in jogos)

    def novos(campo,excluir):
        return [(tid,*novas[tid]) for tid in campo if tid in novas and tid not in excluir]

    f=provincial['fases']
    r={t:i+1 for i,t in enumerate(campo_prov)}
    v,rp=0x8000,0xb000
    fases=(
        ('2026-05-10','2026-05-17',tuple(r[chaves[t]] for j in f['inicial'][:5] for t in j[1:3][::-1])),
        ('2026-05-24','2026-05-31',(v+2,rp+2,v+1,v+5,v+4,rp+1,v+3,r[chaves['Esperanza']])),
        ('2026-06-14','2026-06-19',(v+1,v+2,v+4,v+3)),
        ('2026-06-28',None,(v+1,v+2)),
    )
    decisivos=[]
    for etapa,jogos in f.items():
        n=len(jogos)//2 if etapa!='final' else 1
        for i in range(n):
            legs=jogos[i::n]
            for data,mandante,visitante,x,y in legs:
                pk=(4,3) if etapa=='inicial' and (mandante,visitante)==('Municipal','Lucumillo') else (0,0)
                decisivos.append((chaves[mandante],chaves[visitante],x,y,*pk))
    fonte=[*provincial['fontes'].values()]
    acari={'nome':'Acarí','codigo':'PERU_DIST_ACARI','cid':886,'rid':RID_ACARI,
           'distrital':(RID_PROVINCIAL,8),'salto_provincial':False,'campo':campo_acari,
           'novos':novos(campo_acari,campo_prov),'rodadas':rodadas(RID_ACARI),'fontes':FONTES_ACARI,
           'projecoes':['A publicação identifica o vice sem vaga. O art. 6 fornece os dois descensos de referência.']}
    local={'nome':'Nasca','codigo':'PERU_DIST_NASCA','cid':885,'rid':RID_NASCA,
           'distrital':(RID_PROVINCIAL,0,10),'salto_provincial':False,'campo':campo_nasca,
           'novos':novos(campo_nasca,campo_prov),'rodadas':rodadas(RID_NASCA),
           'fontes':[r['fonte'] for r in distrital['rodadas']],
           'projecoes':[*distrital['divergencias'],'Cinco placares são controles e ficam identificados na fonte da distrital.']}
    prov={'nome':'Nasca','codigo':'PERU_PROV_NASCA','cid':884,'rid':RID_PROVINCIAL,
          'direto':True,'mandos_fixos':True,'pernas':2,'provincial':(63024,9,2),'campo':campo_prov,
          'novos':novos(campo_prov,()),'fases':fases,'decisivos':tuple(decisivos),
          'datas_chave':(('2026-06-19','2026-06-21',chaves['La Legua'],chaves['Municipal']),),
          'fontes':fonte,'projecoes':[
              'A repescagem usa pontos, saldo e gols. O 4–3 Municipal–Lucumillo é de controle. '
              'A inversão da cobrança mantém o campo das quartas, com ordem nominal diferente.',
              'As fases posteriores usam o sorteio publicado como cruzamento de referência.',
          ]}
    return prov,local,acari


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('provincial',type=Path)
    p.add_argument('--distrital',type=Path)
    a=p.parse_args()
    dados=json.loads(a.provincial.read_bytes())
    local=json.loads(a.distrital.read_bytes()) if a.distrital else None
    print(json.dumps(conferir(dados,local),ensure_ascii=False,indent=2))
