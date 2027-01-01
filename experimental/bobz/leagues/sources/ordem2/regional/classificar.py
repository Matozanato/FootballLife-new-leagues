"""Apura as vagas das oito regiões pelos arts. 12 a 15.1 do regulamento de 2026."""
from collections import defaultdict
from difflib import SequenceMatcher
from html import unescape
from itertools import groupby
import json
from pathlib import Path
import re
import sys

from capacidade import DIR, check, normalizar
from resultados import conciliar, rotulo


def estatisticas(ids, partidas):
    # Métricas em ordem regulamentar: pontos, saldo, gols pró, gols fora.
    tabela={tid:[0,0,0,0] for tid in ids}
    for a,b,x,y in partidas:
        if a not in tabela or b not in tabela:
            continue
        p,q=tabela[a],tabela[b]
        p[0]+=3*(x>y)+(x==y)
        q[0]+=3*(y>x)+(x==y)
        p[1]+=x-y; q[1]+=y-x
        p[2]+=x; q[2]+=y
        q[3]+=y
    return tabela


def grupos(ids, chave):
    return [list(g) for _,g in groupby(sorted(ids,key=chave,reverse=True),chave)]


def ordenar(ids, partidas, sorteios):
    geral=estatisticas(ids,partidas)

    def confronto(empatados):
        if len(empatados)==1:
            return empatados
        mini=estatisticas(empatados,partidas)
        for i in range(4):
            chaves=grupos(empatados,lambda t:mini[t][i])
            if len(chaves)>1:
                return [t for g in chaves for t in confronto(g)]
        saida=[]
        for grupo in grupos(empatados,lambda t:geral[t][1:]):
            if len(grupo)>1:
                sorteios.append(sorted(grupo))
            saida.extend(sorted(grupo))
        return saida

    return [t for g in grupos(ids,lambda t:geral[t][0]) for t in confronto(g)],geral


def apurar(edicao):
    jogos=json.loads((DIR/'partidas_2026.json').read_bytes())['jogos']
    por_zona=defaultdict(list)
    ordem=defaultdict(dict)
    for reg,z,_,a,b,x,y,_ in jogos:
        por_zona[reg,z].append((a,b,x,y))
    sorteios=[]
    for z in edicao['zonas']:
        reg,num,ids=z['regiao'],z['zona'],z['inscritos']
        partidas=[(ids[a],ids[b],x,y) for a,b,x,y in por_zona[reg,num]]
        ordem[reg][num]=ordenar(ids,partidas,sorteios)
    saida={}
    for reg,zonas in ordem.items():
        dados={tid:v for _,m in zonas.values() for tid,v in m.items()}
        def colocados(n,*,tamanho=None):
            return [ids[n-1] for ids,_ in zonas.values() if len(ids)>=n and (tamanho is None or len(ids)==tamanho)]
        def melhores(campo,n):
            filas=grupos(campo,lambda t:dados[t])
            for g in filas:
                if 0<n<len(g):sorteios.append(sorted(g))
                n-=len(g)
            return [t for g in filas for t in sorted(g)]
        chave=normalizar(reg)
        primeiros=colocados(1)
        segundos=colocados(2)
        segundos4=colocados(2,tamanho=4)
        segundos3=colocados(2,tamanho=3)
        direta=[]
        if chave=='patagonica':
            direta=colocados(1,tamanho=4)+segundos4
            previa=colocados(1,tamanho=3)+melhores(segundos3,5)[:5]
        elif chave in ('centro','bonaerensepampeananorte'):
            destaques=melhores(segundos4,1)
            direta=primeiros+destaques[:1]
            # No Centro, a relação final e os cruzamentos aplicaram cinco vagas da zona de três.
            total=5 if chave=='centro' else 2
            previa=destaques[1:]+melhores(segundos3,total)[:total]
        elif chave=='bonaerensepampeanasur':
            campeoes=melhores(colocados(1,tamanho=3),2)
            direta=colocados(1,tamanho=4)+campeoes[:2]
            previa=segundos4+campeoes[2:]+melhores(segundos3,3)[:3]
        elif chave=='cuyo':
            direta=colocados(1,tamanho=4)
            previa=segundos4+colocados(1,tamanho=3)+segundos3
        elif chave in ('litoralsur','litoralnorte'):
            corte=2 if chave=='litoralsur' else 1
            previa=primeiros+[t for t in segundos if t not in colocados(2,tamanho=2)]
            previa+=melhores(colocados(3,tamanho=4),corte)[:corte]
        else:
            check(chave=='norte','Região sem regra de classificação')
            previa=primeiros+segundos
        saida[reg]={'2':sorted(previa),'3':sorted(direta)}
    return saida,sorteios


def publicados(pasta,banco):
    edicao=json.loads((banco/'regional.json').read_bytes())
    jogos,pend=conciliar(pasta,banco)
    check(not pend,'Há partidas sem identidade conciliada')
    grafias=defaultdict(lambda:defaultdict(set))
    nomes={normalizar(z['regiao']):z['regiao'] for z in edicao['zonas']}
    for j in jogos:
        for t,n in zip(j['clubes'],j['campo']):
            item=edicao['cadastro'][str(t)]
            grafias[j['regiao'],j['zona']][t].update((n,item['nome'],item.get('nl_nome') or ''))
    s=(pasta/'classificados.html').read_text('utf8')
    volta=2
    zona=0
    reg=None
    saida={v:{'2':[],'3':[]} for v in nomes.values()}
    for tag,par in re.findall(r'<(p|li)\b[^>]*>(.*?)</\1>',s,re.I|re.S):
        t=' '.join(unescape(re.sub(r'<[^>]+>',' ',par)).split())
        chave=normalizar(t)
        if chave.startswith('region') and len(chave)<30:
            reg=nomes.get(chave.removeprefix('region').replace('pampeana','bonaerensepampeana'))
            volta,zona=2,0
        elif reg and chave.startswith('clasificadosa'):
            volta=3 if chave.startswith('clasificadosa3') else 2
            zona=0
        elif reg and chave.startswith('zona') and chave[4:].isdigit():
            num=int(chave[4:])
            if normalizar(reg)=='centro' and num<zona:
                volta=3
            zona=num
        elif reg and zona and tag=='li':
            def semelhança(i,ids):
                cidade=normalizar(edicao['cadastro'][str(i)]['cidade'])
                local=normalizar(t.rpartition('(')[2])
                return max(SequenceMatcher(None,rotulo(t),rotulo(g)).ratio() for g in ids if g)+.5*local.startswith(cidade)
            candidatos=sorted(((semelhança(i,g),i) for i,g in grafias[reg,zona].items()),reverse=True)
            check(len(candidatos)>1 and candidatos[0][0]>candidatos[1][0] and candidatos[0][0]>.49,
                  f'Classificado ambíguo: {reg} {zona}: {t} {candidatos}')
            saida[reg][str(volta)].append(candidatos[0][1])
    for r in saida.values():
        for fase in r:
            check(len(r[fase])==len(set(r[fase])),'Clube repetido na classificação publicada')
            r[fase].sort()
    return saida


if __name__=='__main__':
    pasta,banco,arq=map(Path,sys.argv[1:])
    dados=json.loads((banco/'regional.json').read_bytes())
    real=publicados(pasta,banco)
    previsto,sorteios=apurar(dados)
    resumo={r:{f:len(c) for f,c in v.items()} for r,v in real.items()}
    check([sum(v[str(f)] for v in resumo.values()) for f in (2,3)]==[92,42],f'Publicação incompleta: {resumo}')
    divergencias=[(r,f,sorted(set(real[r][f])-set(c)),sorted(set(c)-set(real[r][f])))
                  for r,v in previsto.items() for f,c in v.items() if c!=real[r][f]]
    check(not divergencias,f'Classificação divergente: {divergencias}')
    rel={'fonte':'https://www.ascensodelinterior.com.ar/noticias/36806/listado-de-los-134-clasificados-a-la-segunda-y-tercera-ronda-del-torneo-regional-federal-amateur-2026/',
         'classificados':real,'quantidades':resumo,'sorteios_de_criterio_esgotado':sorteios,'divergencias':divergencias}
    arq.write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    print(resumo,divergencias)
