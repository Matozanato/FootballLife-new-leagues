"""Concilia a grade de 32 rodadas da Primera C com as zonas e os interzonais do PR 171."""
from collections import Counter
from datetime import datetime
from html import unescape
import json
from pathlib import Path
import re
import sys

from abertura import check
from conmebol.auditar import normalizar

DIR=Path(__file__).resolve().parent
ZONAS=json.loads((DIR.parent/'conmebol/argentina2026.json').read_bytes())['primera_c']['zonas']
ALIAS={'centralcordobarosario':'centralcordobar','leandronalem':'lnalem','leonesfcrosario':'leones',
       'estrelladelsuralejandrokorn':'estrelladelsur','sacachispasfc':'sacachispas','canuelasfc':'canuelas'}


def clubes(pasta):
    s=(pasta/'categoria.html').read_text('utf8')
    slugs=re.findall(r'<a href="/\.\./club/([^"]+)"><img src="[^"]+" title="([^"]+)"',s)
    sites={ALIAS.get(normalizar(n),normalizar(n)):url for url,n in slugs}
    sites['lujan']='lujan/290'
    saida={}
    for zona,inscritos in ZONAS.items():
        for c in inscritos:
            nome=c['nome']
            slug=sites[normalizar(nome)]
            codigo=int(slug.rsplit('/',1)[1])
            check(codigo not in saida,'Clube repetido na Primera C')
            saida[codigo]={**c,'zona':zona,'site':f'https://www.soloascenso.com.ar/club/{slug}'}
    return saida


def rodada(pasta,n):
    s=(pasta/f'fecha-{n}.html').read_text('utf8')
    for r in s.split('<div class="fila">')[1:]:
        times=[(int(i),unescape(nome)) for i,nome in re.findall(
            r'\/logos\/(\d+)\.png"[^>]*>\s*<h3>([^<>]+)</h3>',r)]
        if not times:
            continue
        check(len(times)==2,f'Campo da rodada {n}: {times}')
        dia=re.search(r'<h5>(\d\d\.\d\d\.\d\d)\s',r)
        placar=re.search(r'<h4>\s*(\d+)\s*-\s*(\d+)\s*</h4>',r)
        ficha=re.search(r'/sintesis/[^"/]+/(\d+)',r)
        yield [n,datetime.strptime(dia[1],'%d.%m.%y').date().isoformat() if dia else None,
               times[0][0],times[1][0],int(placar[1]) if placar else None,
               int(placar[2]) if placar else None,int(ficha[1]) if ficha else None]


def preparar(pasta):
    campo=clubes(pasta)
    partidas=[j for n in range(1,33) for j in rodada(pasta,n)]
    check(len(partidas)==448,'A fase regular deve ter 448 jogos')
    check(all(d and a in campo and b in campo and x is not None and y is not None for _,d,a,b,x,y,_ in partidas),
          'Partida da fase de zonas incompleta')
    fonte_mando='https://www.jjurquiza.com.ar/NotasPrimera/Nota4089.html'
    (mercedes,)=[j for j in partidas if j[-1]==45163]
    check(mercedes[2:6]==[283,438,0,5],'A ficha do mando mudou')
    mercedes[2:6]=[438,283,5,0]
    mandos={(a,b) for _,_,a,b,*_ in partidas}
    duplicados={k for k,v in Counter((a,b) for _,_,a,b,*_ in partidas).items() if v>1}
    check(len(mandos)==448 and all((b,a) in mandos for a,b in mandos),
          f'Mandos divergentes: {[j for j in partidas if tuple(j[2:4]) in duplicados]}')
    cruzados=[j for j in partidas if campo[j[2]]['zona']!=campo[j[3]]['zona']]
    check(len(cruzados)==84 and Counter(t for j in cruzados for t in j[2:4])==dict.fromkeys(campo,6),
          'Datas interzonais divergentes')
    tabela={t:[0,0,0] for t in campo}
    for _,_,a,b,x,y,_ in partidas:
        for t,g,c in ((a,x,y),(b,y,x)):
            tab=tabela[t]
            tab[0]+=3*(g>c)+(g==c)
            tab[1]+=g-c
            tab[2]+=g
    classificados={z:sorted((t for t,c in campo.items() if c['zona']==z),key=tabela.get,reverse=True) for z in ZONAS}
    pos=[classificados[z] for z in ZONAS]
    playoffs=[j for n in range(33,39) for j in rodada(pasta,n)]
    inicio={frozenset(j[2:4]) for j in playoffs if j[0]==33}
    esperado={frozenset((pos[0][0],pos[1][0])),frozenset((pos[0][-1],pos[1][-1]))}
    esperado|={frozenset((pos[s][i],pos[1-s][7-i])) for i in range(1,4) for s in (0,1)}
    check(inicio==esperado,f'Cruzamentos iniciais divergentes: {inicio^esperado}')
    acesso=[j for j in playoffs if set(j[2:4])=={pos[0][0],pos[1][0]}]
    check(len(acesso)==2 and acesso[0][4:6]==[0,0] and acesso[1][2:6]==[290,253,3,0],
          'Primeiro acesso diverge do comunicado da AFA')
    return {'regulamento':'https://assets1.afa.com.ar/2026/Lau/Boletin-Especial-6825---Reglamento-del-Campeonato-de-Primera-Division-C-2026.pdf',
            'fixture':'https://www.soloascenso.com.ar/fixture/primera-c/3/1',
            'fixture_afa':'https://www.afa.com.ar/es/posts/primera-c-fixture-para-la-temporada-2026',
            'acesso_certo_afa':'https://www.afa.com.ar/es/posts/lujan-supero-a-berazategui-en-la-final-por-el-ascenso-y-jugara-la-proxima-temporada-en-primera-b',
            'correcao_de_mando':{'ficha':45163,'fonte':fonte_mando},
            'clubes':campo,'partidas':partidas,'tabelas_por_placar':tabela,'ordem_por_placar':classificados,
            'eliminatorias':playoffs}


if __name__=='__main__':
    bancada,saida=map(Path,sys.argv[1:])
    dados=preparar(bancada)
    saida.write_text(json.dumps(dados,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    print([(z,[dados['clubes'][t]['nome'] for t in ordem]) for z,ordem in dados['ordem_por_placar'].items()])
