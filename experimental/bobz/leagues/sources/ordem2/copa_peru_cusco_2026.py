"""Seis grupos de Cusco, dois melhores segundos e chave eliminatória de 2026."""
import json
from pathlib import Path

from abertura import check
from copa_peru_clubes import IDS


def edicao():
    fonte=Path(__file__).with_name('copa_peru_inventario_2026.json')
    ref=json.loads(fonte.read_bytes())['departamentos']['Cusco']
    vin='Vinicunca F.C.'
    huay='C.D. Huayruro de Huanaco'
    ids={vin:IDS['Vinicunca FC'],huay:IDS['Deportivo Huayruro']}
    novos=[]
    for p in ref['participantes']:
        cidade=p['origem'].rsplit(' ',2)[0]
        for n in p['clubes']:
            if n not in ids:
                k=ids[n]=80064+len(novos)
                nome={'UNISPA':'Unión Social Pacopata','C.D. Ccorimayo':'Ccorimayo de Kcallacancha',
                      'F.C. Juventus Estrellas':'Juventus Estrellas de Chila'}.get(n,n)
                novos.append((k,nome,cidade))
    grupos=tuple(tuple(ids[n] for n in grupo) for grupo in (
        (vin,'UNISPA','Diablos Rojos Ccollachapi','Orleans Goleman F.C.'),
        ('Unión Porvenir de Coya','C.D. Ccorimayo','C.D. Agustín Gamarra','C.D. Unión Huáscar'),
        ('Defensor Independiente Ollantaytambo','Manco II','C.D. Alianza Zarzuela'),
        ('F.C. Juventus Estrellas',huay,'C.D. Cultural Wiñay Llaqta','C.D. Túpac Amarú'),
        ('AJI','Millonarios','C.D. Municipal de Urcos','C.S. Pilcopata'),
        ('C.D.A. Palma Real','D.S.C. Lider Ollanta','C.D. Jesuscelense'),
    ))
    aliases={'D.I. Ollantaytambo':'Defensor Independiente Ollantaytambo','C.D. Huayruro':huay,
             'C.D.C. Wiñay Llaqta':'C.D. Cultural Wiñay Llaqta'}
    rodadas=[]
    for tabela in ref['fases'][0]['tabelas']:
        if tabela['tipo']!='jogos': continue
        jogos=[]
        for j in tabela['confrontos']:
            a,b=(ids[aliases.get(j[k],j[k])] for k in ('local','visitante'))
            d,_,mes=j['dia'].split()
            data=f'2026-{6 if mes=="junio" else 7:02d}-{int(d):02d}'
            if (a,b)==(ids['C.D. Municipal de Urcos'],ids['Millonarios']) and not rodadas:
                data='2026-06-25'
            placar=j['placar']
            if not placar:
                check((a,b)==(ids['C.S. Pilcopata'],ids['C.D. Municipal de Urcos']),
                      'Placar de abertura de Cusco ausente')
                placar=(5,2)
            jogos.append((data,a,b,*placar))
        rodadas.append(tuple(sorted(jogos,key=lambda j:j[0])))
    check(len(ids)==22 and len(rodadas)==6 and all(len(r)==10 for r in rodadas),'Campo de Cusco divergente')

    V=0x8000
    v,h,u,p,a,j,d,l=(ids[n] for n in (vin,huay,'UNISPA','Unión Porvenir de Coya','AJI',
                                      'F.C. Juventus Estrellas','Defensor Independiente Ollantaytambo','C.D.A. Palma Real'))

    def serie(a,b,x,y,z,w,p=0,q=0):
        return ((a,b,x,y,0,0),(b,a,z,w,p,q))

    return {
        'nome':'Cusco','cid':867,'rid':63044,'pernas':2,'mandos_fixos':True,
        'campo':list(ids.values()),'novos':novos,'grupos':grupos,'rodadas':rodadas,
        'fases':(
            ('2026-08-01','2026-08-05',(1,257,513,0xd003,769,1025,1281,0xd018)),
            ('2026-08-09','2026-08-16',(V+2,V+1,V+3,V+4)),
            ('2026-08-23',None,(V+1,V+2)),
        ),
        'decisivos':(
            *serie(p,u,2,1,5,1),*serie(v,d,2,0,1,3),*serie(a,j,2,1,2,2),*serie(h,l,5,0,2,0),
            *serie(u,v,0,1,1,2,5,4),*serie(h,a,1,0,2,3),(v,h,2,1,0,0),
        ),
        'fontes':[
            ref['indice'],
            'https://es.wikipedia.org/wiki/Etapa_departamental_del_Cusco_2026',
            'https://www.diarioelsolcusco.pe/articulos/copa-peru-2026-la-liga-departamental-de-cusco-y-sus-clasificados-a-cuartos-de-final',
            'https://diarioelsolcusco.pe/articulos/vinicunca-fc-se-corono-campeon-de-la-etapa-departamental-de-cusco-en-la-copa-peru',
            'https://www.youtube.com/watch?v=yS4FQarA-Lk',
        ],
        'projecoes':[
            'As vagas de melhores segundos comparam os dois subgrupos de quatro de cada metade. '
            'Os segundos dos subgrupos de três não entram nesse corte.',
            'O quadro detalhado dá Pilcopata–Urcos 5–2 e a volta Vinicunca–UNISPA em 1–2 '
            'e 5–4 nos pênaltis. O replay usa Vinicunca 2–1 Huayruro na final, conforme El Sol del Cusco.',
            'A fase de grupos preserva as datas por confronto. As eliminatórias usam datas nominais de rodada.',
        ],
    }
