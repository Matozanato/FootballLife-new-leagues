"""Piura: oito grupos, duas repescagens por campanha e final de 2026."""
import json
from pathlib import Path

from abertura import check
from copa_peru_clubes import IDS


def edicao():
    fonte=Path(__file__).with_name('copa_peru_inventario_2026.json')
    ref=json.loads(fonte.read_bytes())['departamentos']['Piura']
    ids={'Club Atlético Torino':IDS['Atlético Torino'],'C.D. Caysa':IDS['Deportivo Caysa']}
    novos=[]
    for p in ref['participantes']:
        cidade=p['origem'].rsplit(' ',2)[0]
        for n in p['clubes']:
            if n not in ids:
                i=ids[n]=80084+len(novos)
                nome={'Juan Aurich Predregal':'Juan Aurich de Pedregal','C.D. Águila Santa Rosa':'Águila Roja de Santa Rosa',
                      'C.D. Sport Loma':'Sport Loma Negra','Club Alfonso Ugarte':'Defensor Alfonso Ugarte',
                      'C.A. Grau':'Atlético Grau de Vichayal','Estrella Roja':'Estrella Roja de Sullana',
                      'Torino F.C':'Torino FC de Talara','C.D. Marcavelica':'Defensor Marcavelica'}.get(n,n)
                novos.append((i,nome,cidade))
    grupos_nomes=(
        ('F.C. Jibaja Che','Municipal de Ayabaca','Academia San Antonio'),
        ('Club Atlético Torino','Municipal de Vice','A.D. Diablos Rojos'),
        ('Estudiantes F.C.','C.D. Sport Loma','C.A. Grau'),
        ('C.D.C. Ramón Castilla','Estrella Roja','Los Tigres de Ayabaca'),
        ('C.D. 5 de Febrero','C.D. Caysa','Real F.C.'),
        ('Juan Aurich Predregal','C.D. Águila Santa Rosa','Torino F.C'),
        ('Club Alfonso Ugarte','Sport Chorillos','C.D. Ciclón del Alto'),
        ('C.C.D. San Martín Occidente','C.D. Marcavelica','C.D. Francisco Bolognesi'),
    )
    grupos=tuple(tuple(ids[n] for n in p) for p in grupos_nomes)
    a,b,c,d,e,f,g,h=(p[0] for p in grupos_nomes)
    ca,ag,lo,ma=(grupos_nomes[i][1] for i in (4,5,2,7))
    gp2,gp4=(p[1:] for p in (grupos_nomes[1],grupos_nomes[3]))
    controle={
        (a,'Municipal de Ayabaca'):(3,0),('Municipal de Ayabaca',a):(0,3),
        ('Academia San Antonio','Municipal de Ayabaca'):(0,0),
        ('Municipal de Ayabaca','Academia San Antonio'):(0,0),
        (gp2[1],gp2[0]):(0,0),(gp2[0],b):(0,3),
        (d,gp4[1]):(3,0),(gp4[1],d):(0,3),(gp4[0],gp4[1]):(0,0),(gp4[1],gp4[0]):(3,0),
        (ag,f):(0,0),('Torino F.C',f):(0,3),
        ('C.D. Francisco Bolognesi',ma):(0,1),
    }
    aliases={'C.C.D. San Martín':h,'Juan Aurich Pedregal':f,'Torino F.C.':'Torino F.C'}
    dias=('2026-06-27','2026-07-05','2026-07-12','2026-07-15','2026-07-19','2026-07-26')
    rodadas=[];provisoria=[]
    for tabela,data in zip((t for t in ref['fases'][0]['tabelas'] if t['tipo']=='jogos'),dias,strict=True):
        jogos=[]
        for partida in tabela['confrontos']:
            x,y=(aliases.get(partida[k],partida[k]) for k in ('local','visitante'))
            dia=partida['dia'].split()
            data_j=f'2026-{6 if dia[-1]=="junio" else 7:02d}-{int(dia[0]):02d}' if dia[0].isdigit() else data
            placar=partida['placar']
            if placar is None:
                placar=controle[x,y];provisoria.append(f'{x}–{y}: {placar[0]}–{placar[1]}')
            jogos.append((data_j,ids[x],ids[y],*placar))
        rodadas.append(tuple(jogos))
    check(len(ids)==24 and sum(map(len,rodadas))==48,'Campo de Piura divergente')
    a,b,c,d,e,f,g,h,ca,ag,lo,ma=(ids[n] for n in (a,b,c,d,e,f,g,h,ca,ag,lo,ma))
    V,S,R=0x8000,0xe000,0xb000

    def serie(x,y,i,j,k,l,p=0,q=0):
        return ((x,y,i,j,0,0),(y,x,k,l,p,q))

    return {
        'nome':'Piura','cid':868,'rid':63045,'pernas':2,'mandos_fixos':True,
        'campo':list(ids.values()),'novos':novos,'grupos':grupos,'rodadas':rodadas,
        'fases':(
            ('2026-08-01','2026-08-09',(S+4,1,S+3,257,S+1,513,S+2,769,1793,1025,1537,1281)),
            ('2026-08-12','2026-08-16',(R+2,V+1,V+5,V+3,R+1,V+2,V+6,V+4)),
            ('2026-08-23','2026-08-30',(V+3,V+4,V+2,V+1)),
            ('2026-09-06',None,(V+2,V+1)),
        ),
        'decisivos':(
            *serie(a,ma,2,0,3,1,5,4),*serie(b,ca,1,0,2,1,6,7),*serie(c,ag,0,3,3,3),
            *serie(d,lo,2,0,3,0),*serie(e,h,1,1,1,0),*serie(f,g,0,3,1,2),
            *serie(ma,ca,2,0,3,0),*serie(ag,h,2,3,4,1),*serie(b,a,4,0,1,3),*serie(lo,g,1,0,2,1,4,3),
            *serie(g,b,2,1,2,0),*serie(ca,h,1,1,0,0,2,4),(ca,b,0,3,0,0),
        ),
        'fontes':[
            ref['indice'],
            'https://elcomercio-diariocorreo-prod.cdn.arcpublishing.com/deportes/listo-el-fixture-de-la-siguiente-fase-de-la-departamental-copa-peru-noticia/',
            'https://voz.pe/social/article/33982',
            'https://www.futbolperuano.com/copa-peru/noticias/atletico-torino-entre-clasificados-de-la-liga-departamental-piura-en-copa-peru-2026-595438',
            'https://www.futbolperuano.com/copa-peru/noticias/atletico-torino-clasifico-a-semifinales-liga-departamental-piura-en-copa-peru-2026-596412',
            'https://diariocorreo.pe/deportes/atletico-torino-y-caysa-pasan-a-la-etapa-nacional-de-la-copa-peru-en-piura-noticia/',
        ],
        'projecoes':[
            'O replay fecha os 12 classificados publicados. Os jogos sem placar na fase de grupos '
            'recebem resultados de controle, incluindo os casos de partidas suspensas ou sem programação. '
            'A carreira gera os mandos e apura a disputa normalmente. Controles: '+ '; '.join(provisoria),
            'O quadro da liga homologou Torino. A candidata não simula a decisão administrativa de 2026.',
            'As duas repescagens usam campanha. A liga publicou Jibaja Che antes de Caysa entre os eliminados.',
        ],
    }
