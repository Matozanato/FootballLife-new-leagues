"""Grupos, seis séries, dois triangulares e final de Puno em 2026."""
from collections import defaultdict
import json
from pathlib import Path

from abertura import check
from copa_peru_clubes import IDS


def edicao():
    arquivo=Path(__file__).with_name('copa_peru_inventario_2026.json')
    ref=json.loads(arquivo.read_bytes())['departamentos']['Puno']
    leo,cef='C.S.D. Leones de Anccaca','CEFUT Juliaca'
    ids={leo:IDS['Leones de Anccaca'],cef:IDS['CEFUT Juliaca FC']}
    novos=[]
    for p in ref['participantes']:
        cidade=p['origem'].rsplit(' ',2)[0]
        for n in p['clubes']:
            if n not in ids:
                k=ids[n]=80156+len(novos)
                nome={'José Gálvez':'José Gálvez de Yunguyo','C.D. Sport Águila':'Sport Águila de Chucasuyo',
                      'C.D. Atlético Miner':'Atlético Miner de Sina'}.get(n,n)
                novos.append((k,nome,cidade))
    aliases={'F.C. Túpac Amaru':'F.C. Pucará Túpac Amaru','San José de LLungo':'San José de Llungo'}
    grupos_nomes=(
        ('C.D. Municipal de Orurillo','San José de Llungo','C.D. Sport Águila','C.D. Unión Fuerza Minera'),
        (cef,'C.D. Municipal Aymaña','F.C. Macarí','C.C. Panamericana F.C. Zepita'),
        ('C.D. Unión Cocaci','C.D. Credicoop San Román','José Gálvez','F.C. Pucará Túpac Amaru'),
        ('C.D. Dinamos de Asillo',leo,'C.D. Municipal Ajoyani','F.C. Transportistas Sandinos'),
        ('Universitario de Azángaro','C.D. Atlético Miner','C.D. Estudiantes IESPPEF','C.A. Flores Talentos'),
    )
    grupos=tuple(tuple(ids[n] for n in g) for g in grupos_nomes)
    dinam,oru,uni,coc=(ids[n] for n in ('C.D. Dinamos de Asillo','C.D. Municipal de Orurillo',
                                        'Universitario de Azángaro','C.D. Unión Cocaci'))

    def rodadas(indice):
        for t in ref['fases'][indice]['tabelas']:
            if t['tipo']!='jogos': continue
            jogos=[]
            for j in t['confrontos']:
                a,b=(ids[aliases.get(j[k],j[k])] for k in ('local','visitante'))
                d,_,mes=j['dia'].split()
                jogos.append((f'2026-{("junio","julio","agosto").index(mes)+6:02d}-{int(d):02d}',a,b,*j['placar']))
            yield tuple(sorted(jogos,key=lambda j:j[0]))

    abertura=tuple(rodadas(0))
    tabela=defaultdict(lambda:[0,0,0,0])
    for rodada in abertura:
        for _,a,b,x,y in rodada:
            for k,g,s in ((a,x,y),(b,y,x)):
                linha=tabela[k]
                linha[0]+=3 if g>s else int(g==s)
                linha[1]+=int(g>s);linha[2]+=g-s;linha[3]+=g
    ordem=[sorted(g,key=tabela.get,reverse=True) for g in grupos]
    cortes={k:g*256+i+1 for g,gg in enumerate(ordem) for i,k in enumerate(gg[:2])}
    terceiros=sorted((g[2] for g in ordem),key=tabela.get,reverse=True)[:2]
    cortes.update((k,0xe101+i) for i,k in enumerate(terceiros))
    ida,volta=tuple(rodadas(1))
    retornos={(a,b):(b,a,x,y) for _,b,a,x,y in volta}
    refs=[];decisivos=[];vencedores=[]
    for _,a,b,x,y in ida:
        _,_,z,w=retornos[a,b]
        p,q=(4,2) if b==ids[cef] else (0,0)
        saldo=x+w-y-z
        check(saldo!=0 or p!=q,'Desempate de Puno sem registro')
        refs.extend((cortes[b],cortes[a]))
        decisivos.extend(((a,b,x,y,0,0),(b,a,z,w,p,q)))
        vencedores.append(a if saldo>0 or (saldo==0 and q>p) else b)
    triangulares=tuple(rodadas(2))
    campo_final=list(dict.fromkeys(k for rd in triangulares for _,a,b,_,_ in rd for k in (a,b)))
    check(len(ids)==20 and len(campo_final)==6 and set(campo_final)==set(vencedores),'Campo final de Puno divergente')
    return {
        'nome':'Puno','cid':872,'rid':63053,'pernas':2,'campo':list(ids.values()),'novos':novos,
        'etapas_grupos':[
            {'rid':63053,'campo':list(ids.values()),'grupos':grupos,'rodadas':abertura,'pernas':2,
             'chaves':((min(j[0] for j in ida),min(j[0] for j in volta),tuple(refs)),),'decisivos':decisivos},
            {'rid':63054,'campo':campo_final,'grupos':((ids[cef],dinam,oru),(ids[leo],uni,coc)),
             'rodadas':triangulares,'pernas':2,
             'refs':[vencedores.index(k)+1 for k in campo_final],
             'chaves':(('2026-08-23',None,(1,257)),),'decisivos':((ids[cef],ids[leo],1,2,0,0),)},
        ],
        'fontes':[
            ref['indice'],
            'https://www.futbolperuano.com/copa-peru/noticias/copa-peru-2026-quedaron-definidos-los-12-clasificados-a-la-segunda-fase-de-la-liga-departamental-de-puno-590809',
            'https://www.futbolperuano.com/copa-peru/noticias/resultado-de-vuelta-de-la-fase-2-de-la-etapa-departamental-de-puno-de-copa-peru-2026-592669',
            'https://www.futbolperuano.com/copa-peru/noticias/equipo-liga-departamental-puno-clasifico-en-mesa-a-etapa-nacional-copa-peru-2026-596457',
            'https://www.futbolperuano.com/copa-peru/noticias/puno-tiene-a-su-campeon-de-la-liga-departamental-en-la-copa-peru-2026-597392',
        ],
        'projecoes':[
            'Macarí e Estudiantes são os dois terceiros de referência. As séries usam as datas nominais de cada rodada.',
            'O replay usa a tabela homologada após o recurso de CEFUT contra Dinamos. '
            'A carreira apura os resultados da edição simulada sem repetir o recurso de 2026.',
        ],
    }
