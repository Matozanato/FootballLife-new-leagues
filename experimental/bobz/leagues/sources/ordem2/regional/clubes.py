"""Concilia o catálogo de plantéis com o nome, a sede e o fixture de cada clube."""
from collections import defaultdict
from difflib import SequenceMatcher
from html import unescape
from pathlib import Path
import json
import re
from resultados import conciliar,normalizar


def comparar(pasta,bancada):
    ed=json.loads((bancada/'regional.json').read_bytes())
    jogos,pend=conciliar(pasta,bancada)
    assert not pend
    grafias=defaultdict(set)
    for j in jogos:
        for t,n in zip(j['clubes'],j['campo']):grafias[t].add(n)
    s=(pasta/'solo.html').read_bytes().decode('utf8')
    fichas=[(url.replace('/../','/'),unescape(n)) for url,n in re.findall(
        r'<a\b[^>]*href="([^"]*/club/[^"]+)"[^>]*>\s*<img[^>]*title="([^"]*)"',s,re.S|re.I)]
    def normal(n):
        n=re.sub(r'\b(?:club|social|deportivo|deportiva|deportes|atlético|atlética|asociación|cultural|fútbol|football|de|del|la|clubes)\b',' ',n.lower())
        return normalizar(n)
    def formas(n):
        limpio=n.split('(')[0]
        return {v for v in (normalizar(n),normal(n),normal(limpio),normalizar(limpio)) if v}
    perfiles=[(url,n,formas(n),normal(n.split('(')[-1]) if '(' in n else '') for url,n in fichas]
    salida={}
    for tid,club in ed['cadastro'].items():
        nomes=grafias[int(tid)]|{club['nome'],club.get('nl_nome') or ''}
        forma=set.union(*(formas(n) for n in nomes))
        ciudades={normal(club['cidade']),normal(club['provincia'])}
        ciudades.update(normal(n.split('(')[-1]) for n in nomes if '(' in n)
        ciudades.discard('')
        def indicio(f):
            _,n,opciones,sede=f
            exacto=max([len(a) for a in opciones&forma]+[0])
            parecidos=max(SequenceMatcher(None,a,b).ratio() for a in forma for b in opciones)
            geo=max([SequenceMatcher(None,sede,b).ratio() for b in ciudades]+[0])
            return parecidos+.20*geo+.01*min(exacto,14)
        candidatas=sorted(((indicio(f),f[0],f[1]) for f in perfiles),reverse=True)
        salida[tid]={'nome':club['nome'],'cidade':club['cidade'],'grafias':sorted(grafias[int(tid)]),'provincia':club['provincia'],
                     'fontes':[(round(sc,3),url,n) for sc,url,n in candidatas[:3]]}
    return salida

if __name__=='__main__':
    import sys
    pasta=Path(sys.argv[1])
    (pasta/'mapa-solo.json').write_text(json.dumps(comparar(pasta,Path(sys.argv[2])),ensure_ascii=False,indent=1),'utf8')
