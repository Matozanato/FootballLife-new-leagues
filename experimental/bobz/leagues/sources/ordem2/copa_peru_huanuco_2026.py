"""Huánuco em 2026: cinco fases com repescagem entre duas rodadas."""
from copa_peru_clubes import IDS

EVZ,CON=IDS['Atlético EVZA'],IDS['Constructores de Uchiza']
(PER,MIG,BER,CAC,UGA,GAL,JUV,HUY,MOR,PAR,PAU,CHA,
 ANG,MOL,PED,CAS,TIN,COC,AYP,SMG,SJO,HUA)=range(80035,80057)
V,R,E=0x8000,0xb000,0xc000
CAMPO=[EVZ,CON,*range(80035,80057)]


def serie(a,b,x,y,z,w,p=0,q=0):
    return ((a,b,x,y,0,0),(b,a,z,w,p,q))


PRIMEIRA=(
    serie(PER,MIG,2,1,2,0),serie(BER,CAC,4,0,1,2),
    serie(UGA,EVZ,1,3,9,0),serie(GAL,JUV,0,1,2,2),
    serie(HUY,MOR,0,0,1,1,3,4),serie(PAR,CON,0,4,0,0),
    serie(PAU,CHA,1,2,4,1),serie(ANG,MOL,1,0,4,3,3,1),
    serie(PED,CAS,1,1,1,1,4,3),serie(TIN,COC,0,0,2,1),
    serie(AYP,SMG,1,1,3,1),serie(SJO,HUA,6,1,1,4),
)
SEGUNDA=(
    serie(BER,SJO,2,1,3,3),serie(CON,JUV,1,0,3,2,7,6),
    serie(CAS,MIG,1,0,2,3),serie(COC,SMG,2,1,1,1),
    serie(MOL,EVZ,0,0,4,0),serie(HUY,CHA,1,2,2,1),
)
TERCEIRA=(serie(EVZ,CAS,1,1,0,1),serie(BER,COC,0,0,2,3),serie(JUV,CHA,0,2,2,0))
SEMIS=(serie(BER,EVZ,0,5,0,1),serie(CON,CHA,2,0,1,1))

HUANUCO={
    'nome':'Huánuco','codigo':'PERU_DEP_HUANUCO','cid':864,'rid':63041,'pernas':2,
    'direto':True,'mandos_fixos':True,'campo':CAMPO,
    'novos':list(zip(range(80035,80057),(
        'Pericos FC','Miguel Grau UDH','Canteras Bernabéu','Sport Cachicoto','Alfonso Ugarte Marona',
        'Los Galácticos','Juventus Bella','Municipal Huayranga','La Morada','Unión Paraíso',
        'Paucaco','Municipal de Chacos','Ángeles San Rafael','Social Molinos','San Pedro de Muña',
        'Castle FC','Juventud Tingo Chico','Atlético Cochapampa','Santa Rosa Ayapiteg',
        'San Miguel de Chichipón','San José de Huacaybamba','Real Huancachaca',
    ),(
        'Leoncio Prado','Huánuco','Huánuco','Huamalíes','Marona','Tocache','Tingo María','Tocache',
        'Marañón','Marañón','Huamalíes','Ambo','Ambo','Pachitea','Pachitea','Ambo','Dos de Mayo',
        'Lauricocha','Yarowilca','Huacaybamba','Huacaybamba','Dos de Mayo',
    ),strict=True)),
    'fases':(
        ('2026-06-20','2026-06-27',tuple(CAMPO.index(k)+1 for jogos in PRIMEIRA for k in jogos[0][1::-1])),
        ('2026-07-05','2026-07-10',(V+12,V+2,V+4,V+6,V+1,V+9,V+11,V+10,V+3,V+8,V+7,V+5)),
        ('2026-07-17','2026-07-24',(V+3,V+5,V+4,V+1,V+6,V+2)),
        ('2026-07-29',None,(R+32+1,R+64+1)),
        ('2026-08-01','2026-08-08',(E+64+1,E+64+2,E+64+3,V+1)),
        ('2026-08-16',None,(V+2,V+1)),
    ),
    'decisivos':(
        *(j for s in (*PRIMEIRA,*SEGUNDA,*TERCEIRA) for j in s),
        (CON,COC,4,1,0,0),
        *(j for s in SEMIS for j in s),
        (CON,EVZ,0,1,0,0),
    ),
    'fontes':[
        'https://tudiariohuanuco.pe/deporte/copa-peru-estos-son-los-12-mejores-en-la-primera-ronda-de-la-etapa-departamental/',
        'https://tudiariohuanuco.pe/deporte/la-copa-peru-avanza-a-la-tercera-fase-de-la-etapa-departamental-en-huanuco/',
        'https://tudiariohuanuco.pe/deporte/constructores-de-uchiza-mantiene-la-fe-en-la-copa-peru/',
        'https://en.wikipedia.org/wiki/2026_Ligas_Departamentales_del_Per%C3%BA#Liga_Departamental_de_Huánuco',
    ],
    'projecoes':[
        'Na referência, Constructores recebeu convite pela campanha na segunda fase e eliminou '
        'Cochapampa, melhor perdedor da terceira. A abertura projeta a aplicação do ranking '
        'de pontos, saldo e gols para escolher ambos os participantes em outra campanha.',
        'O replay usa a volta de Cochapampa pelo índice e 7–6 nos pênaltis de Juventus–Constructores '
        'pela imprensa local. Os relatos divergentes preservam os classificados.',
    ],
}


def provincial(referencia):
    existentes={'EVZA':EVZ,'GRAU':MIG,'CB':BER}
    times=existentes.copy()
    novos=[]
    for codigo,(nome,cidade) in referencia['clubes'].items():
        if codigo in times: continue
        tid=80446+len(novos)
        times[codigo]=tid
        novos.append((tid,nome,cidade))
    grupos=tuple(tuple(times[t] for t in g) for g in referencia['grupos'])
    quad=referencia['quad']
    rodadas=tuple(tuple((j['data'],times[j['mandante']],times[j['visitante']],
                         *(j['resultado'] or j['controle'])) for j in rodada)
                  for rodada in referencia['rodadas'])
    # A data nominal da rodada precisa ser a primeira data no programa.
    rodadas=tuple(tuple(sorted(r,key=lambda j:j[0])) for r in rodadas)
    series=referencia['chave_de_quartas']
    ordem=(1,0,3,2)
    placares=[]
    datas_chave=[]
    for i in ordem:
        s=series[i]
        ida,volta=s['jogos']
        for d,a,b,x,y in (ida,volta):
            p,q=s.get('penaltis',(0,0)) if d==volta[0] else (0,0)
            placares.append((times[a],times[b],x,y,p,q))
        if volta[0]!='2026-05-23':
            datas_chave.append(('2026-05-23',volta[0],times[volta[1]],times[volta[2]]))
    return {
        'nome':'Huánuco','codigo':'PERU_PROV_HUANUCO','cid':890,'rid':63082,
        'campo':[t for g in grupos for t in g],'grupos':grupos,'pernas':1,'novos':novos,
        'provincial':(63041,0,3,4),'mandos_fixos':True,'rodadas':rodadas,
        'fases':(('2026-05-17','2026-05-23',(257,4,259,2,1,260,258,3)),),
        'decisivos':tuple(placares),'liga_final':63083,'datas_chave':tuple(datas_chave),
        'rodadas_finais':tuple((r['rodada'],d,times[a],times[b],x,y)
                               for r in quad for d,a,b,x,y in r['jogos']),
        'fontes':list(referencia['fontes'].values()),
        'projecoes':[
            'Os seis placares sem publicação integral e o jogo cancelado entram somente como controles. '
            'Os oito classificados, os cruzamentos e as três vagas departamentais foram publicados.',
            'A volta Miguel Grau–2 de Enero usa 3–0 administrativo no replay. '
            'A terceira rodada de grupos tem data nominal.',
        ],
    }
