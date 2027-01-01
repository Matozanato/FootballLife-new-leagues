"""Confere a edição da Tradición Copera que atravessa a virada civil."""
from collections import Counter
from datetime import date
from fractions import Fraction
import json
from pathlib import Path

from abertura import check

EDICAO=json.loads(Path(__file__).with_name('tradicion_copera_2026.json').read_bytes())


def cabecalho(ids):
    def nums(seq):
        return '{'+','.join(map(str,seq))+'}'

    grupos=list(EDICAO['grupos'].values())
    jogos=[[j for j in EDICAO['jogos'] if j[1]==g] for g in range(1,5)]
    s=['static const uint32_t tc_clubes[4][6]='+nums(nums(ids[t] for t in g) for g in grupos)+';',
       'static const uint8_t tc_larguras[4]='+nums(map(len,grupos))+';',
       'static const uint8_t tc_jogos[4]='+nums(map(len,jogos))+';',
       'static const uint8_t tc_janeiro[4]='+nums(sum(j[2][:4]=='2027' for j in g) for g in jogos)+';',
       'static const uint8_t tc_rodadas[4][30]='+nums(nums(j[0] for j in g) for g in jogos)+';',
       'static const uint8_t tc_datas[3][2]='+nums(nums((date.fromisoformat(d)-date(2027,1,1)).days for d in f[:2])
                                                for f in EDICAO['eliminatorias'])+';',
       'static const uint8_t tc_mandos[4][30][2]={']
    for times,g in zip(grupos,jogos,strict=True):
        anos=[j[2][:4] for j in g]
        check(anos==sorted(anos),'Mandos de janeiro precisam ficar no final da grade')
        s.append('  '+nums(nums((times.index(j[3]),times.index(j[4]))) for j in g)+',')
    return '\n'.join((*s,'};',''))


def acumular(jogos, linhas):
    for r,g,d,a,b,x,y,nota in jogos:
        if x is None:
            continue
        for t,p,q in ((a,x,y),(b,y,x)):
            v=linhas[t]
            v[0]+=3*(p>q)+int(p==q)
            v[1]+=1
            v[2]+=int(p>q)
            v[3]+=int(p==q)
            v[4]+=int(p<q)
            v[5]+=p
            v[6]+=q
            v[7]+=p-q


def apurar(grupos, jogos):
    linhas={t:[0]*8 for times in grupos.values() for t in times}
    acumular(jogos,linhas)
    return linhas


def classificar(grupos, tabela):
    def merito(t):
        v=tabela[t]
        return v[0],v[7],v[5]

    check(all(tabela[t][1]==2*(len(times)-1) for times in grupos.values() for t in times),
          'Os classificados dependem da última rodada dos grupos')
    posicoes=[sorted(times,key=merito,reverse=True) for times in grupos.values()]
    check(all(merito(p[0])!=merito(p[1])!=merito(p[2]) for p in posicoes),'Empate na ordem das quartas')
    ponderar=lambda t:tuple(Fraction(v,tabela[t][1]) for v in merito(t))
    acumulada=sorted(tabela,key=ponderar)
    check(ponderar(acumulada[1])!=ponderar(acumulada[2]),'Empate na fronteira do descenso')
    # Projeção de cruzamentos A/B e C/D enquanto a LINFA não publica a chave.
    chaves=[[posicoes[g^1][1],v[0]] for g,v in enumerate(posicoes)]
    return {'quartas':chaves,'retornos_liga_origem':acumulada[:2]}


def simular(jogos,cenario):
    clubes=EDICAO['grupos']
    potencia={t:(i if cenario else -i) for campo in clubes.values() for i,t in enumerate(campo)}
    proj=[]
    for r,g,d,a,b,x,y,nota in jogos:
        if x is None:
            q=potencia[a]-potencia[b]
            x,y=max(0,2*q),max(0,-2*q)
        proj.append([r,g,d,a,b,x,y,nota])
    return proj


def conferir():
    grupos=EDICAO['grupos']
    jogos=EDICAO['jogos']
    perfis=Counter(g for _,g,*_ in jogos)
    check([len(v) for v in grupos.values()]==[6,5,6,6] and
          perfis=={1:30,2:20,3:30,4:30},'Dimensão dos grupos divergente')
    for g,campo in grupos.items():
        partidas=Counter((a,b) for _,z,_,a,b,*_ in jogos if z==int(g))
        check(partidas=={(a,b):1 for a in campo for b in campo if a!=b},'Mandos duplicados ou ausentes')
    real=apurar(grupos,jogos)
    for grupo in EDICAO['tabelas_publicadas'].values():
        check(all(real[clube]==dados for clube,*dados in grupo),'A reconstituição difere da tabela publicada')
    anos=Counter(d[:4] for _,_,d,*_ in jogos)
    check(anos=={'2026':99,'2027':11},'A virada civil mudou a composição das rodadas')
    cenarios=[]
    for c in (0,1):
        proj=simular(jogos,c)
        antes=apurar(grupos,[j for j in proj if j[2][:4]=='2026'])
        check(all(v[1]<10 for t,v in antes.items() if t in grupos['1']),'A décima rodada entrou antes da virada')
        # O transporte reproduz a perda da rodada de dezembro da memória viva.
        retomado=json.loads(json.dumps(antes))
        acumular([j for j in proj if j[2][:4]=='2027'],retomado)
        check(retomado==apurar(grupos,proj),'A soma em janeiro perdeu resultados anteriores')
        cenarios.append(classificar(grupos,retomado))
    check(cenarios[0]!=cenarios[1],'Os cenários precisam produzir direitos diferentes')
    return {'inscritos':len(real),'mandos':dict(anos),'placares_publicados':sum(j[5] is not None for j in jogos),
            'cenarios':cenarios}


if __name__=='__main__':
    print(json.dumps(conferir(),ensure_ascii=False,indent=2))
