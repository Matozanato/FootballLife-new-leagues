"""Concilia os cruzamentos publicados com os classificados do Regional."""
from collections import defaultdict
from difflib import SequenceMatcher
from html import unescape
import json
from pathlib import Path
import re
import sys

from capacidade import check, normalizar
from resultados import conciliar, rotulo
from classificar import publicados


def ler(pasta,banco):
    edicao=json.loads((banco/'regional.json').read_bytes())
    cadastro=edicao['cadastro']
    jogos,pend=conciliar(pasta,banco)
    check(not pend,'Campo original tem cruzamentos sem identidade')
    aliases=defaultdict(lambda:defaultdict(set))
    regioes={normalizar(z['regiao']):z['regiao'] for z in edicao['zonas']}
    for j in jogos:
        for t,n in zip(j['clubes'],j['campo']):
            c=cadastro[str(t)]
            aliases[j['regiao']][t].update((c['nome'],c.get('nl_nome') or '',n))
    fases=[]
    classificados=publicados(pasta,banco)
    elegiveis={r:set(c['2']) for r,c in classificados.items()}
    for f in (218,219,222,223):
        s=(pasta/f'partidos-{f}.html').read_text('utf8')
        reg=None
        grupos=defaultdict(list)
        ultimo=None
        for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr\s*>',s,re.I|re.S):
            cols=[' '.join(unescape(re.sub(r'<[^>]+>',' ',c)).split())
                  for c in re.findall(r'<td\b[^>]*>(.*?)</td\s*>',tr,re.I|re.S)]
            if len(cols)==1 and normalizar(cols[0]).startswith('region'):
                chave=normalizar(cols[0]).removeprefix('region').replace('pampeana','bonaerensepampeana')
                reg=regioes.get(chave)
                ultimo=None
            if not reg:
                continue
            if len(cols)==3 and ultimo:
                m=re.search(r'^CLASIFIC[ÓO]\s*:\s*(.*?)\s+(?:-\s*)?GLOBAL\s*:',cols[1],re.I)
                if m:
                    ultimo[-1].append(m[1])
                continue
            if len(cols)!=7:
                continue
            if cols[0] in ('Ida','Vuelta') and 'vs' in cols[3].lower():
                def identificar(grafia):
                    local=normalizar(grafia.rpartition('(')[2])
                    def comparar(t):
                        cidade=normalizar(cadastro[str(t)]['cidade'])
                        return .5*local.startswith(cidade)+max(SequenceMatcher(None,rotulo(grafia),rotulo(n)).ratio()
                                                              for n in aliases[reg][t] if n)
                    melhor=sorted(((comparar(i),i) for i in elegiveis[reg]),reverse=True)
                    check(len(melhor)>1 and melhor[0][0]>melhor[1][0] and melhor[0][0]>.49,
                          f'Clube ambíguo na fase {f}: {reg} {grafia} {melhor[:3]}')
                    return melhor[0][1]
                a,b=map(identificar,cols[1:6:4])
                gols=[int(x) if x.isdecimal() else None for x in cols[2:5:2]]
                if f==218 and cols[:2]==['Ida','Sanjustino (San Justo)']:
                    # A nota do jogo registra 1–0, compatível com o agregado e os pênaltis.
                    check(gols==[0,0],'A publicação do Sanjustino mudou')
                    gols=[1,0]
                ultimo=[cols[0],a,b,*gols,cols[6],[]]
                grupos[reg].append(ultimo)
            elif ultimo and not cols[0] and not cols[3]:
                ultimo[-1].extend(txt for txt in (cols[1],cols[5]) if 'penal' in txt.lower())
        ganhadores={}
        for reg,partidas in grupos.items():
            pares=defaultdict(list)
            for p in partidas:
                pares[frozenset(p[1:3])].append(p)
            check(len(pares)*2==len(elegiveis[reg]) and set.union(*(set(p) for p in pares))==elegiveis[reg],
                  f'Fase {f}: participantes diferentes em {reg}')
            ganhadores[reg]=[]
            for p in pares.values():
                check(len(p)==2 and p[0][0]=='Ida' and p[1][0]=='Vuelta' and p[0][1:3]==p[1][1:3][::-1],
                      f'Fase {f}: eliminatória inconsistente em {reg}: {p}')
                ida,volta=p
                if None in ida[3:5]+volta[3:5]:continue
                a,b=ida[1:3]
                saldo=ida[3]-ida[4]-volta[3]+volta[4]
                if saldo:
                    ganhadores[reg].append(a if saldo>0 else b)
                else:
                    check(volta[-1],f'Tanda sem ganhador publicado em {f}, {reg}: {a}, {b}')
                    vencedor=max((a,b),key=lambda t:max(SequenceMatcher(None,rotulo(volta[-1][0]),rotulo(n)).ratio()
                                                       for n in aliases[reg][t] if n))
                    ganhadores[reg].append(vencedor)
        fases.append({'referencia':f'https://www.ascensodelinterior.com.ar/tdi/resultados/{f}/',
                      'partidas':dict(grupos),'vencedores':ganhadores})
        elegiveis={r:set(ids)|set(classificados[r]['3'] if f==218 else []) for r,ids in ganhadores.items()}
    return fases


if __name__=='__main__':
    pasta,banco,saida=map(Path,sys.argv[1:])
    fases=ler(pasta,banco)
    saida.write_text(json.dumps(fases,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    print([sum(map(len,f['partidas'].values())) for f in fases])
