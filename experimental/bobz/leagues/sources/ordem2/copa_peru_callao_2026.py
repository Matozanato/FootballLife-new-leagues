"""Campo, mandos e placares de referência da etapa departamental do Callao."""
from copa_peru_clubes import IDS
from datetime import date,timedelta

PAL, EST = IDS['Juventud Palmeiras'], IDS['Estrella Roja']
VEN, PEN, JOT, RC8, HAC, INT, GEN, TOD, CAL, STE, JOB, PAC, SAN, UNI = range(79864,79878)
NOVOS=tuple(zip(range(79864,79878),(
    'Municipal de Ventanilla','Cultural Peñarol','Los Jotitas','Academia RC8',
    'Hacienda San Agustín','Íntimos de Reynoso','Deportivo Gentlemen',
    'Defensor Todos Unidos','Calidad Porteña','Stella Maris','FC JOB 05',
    'Pachapool FC','Santa Marina Norte','Unión Nacional',
),(
    'Ventanilla','Carmen de la Legua','Mi Perú','La Perla','Callao','Carmen de la Legua',
    'Bellavista','Dulanto','La Perla','Bellavista','Bellavista','Ventanilla','Callao','Mi Perú',
),strict=True))
FONTES=[
    'https://prensachalaca.com/deportes/copa-peru-2026-estos-son-los-grupos-y-partidos-de-la-fecha-1-de-la-etapa-departamental-del-callao/',
    'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_del_Callao',
    'https://www.youtube.com/watch?v=bnRRKTK-Kog',
    'https://www.youtube.com/watch?v=RMMCpvsVgYQ',
    'https://www.segundaperu.org/2026/09/50-equipos-50-historias-juventud.html',
]
CALLAO={
    'nome':'Callao','cid':850,'rid':63019,
    'campo':[PAL,EST,RC8,CAL,*(t for t in range(79864,79878) if t not in (RC8,CAL))],
    'novos':NOVOS,'fontes':FONTES,'grupos':((VEN,PEN,JOT,RC8),(EST,HAC,INT,GEN),(PAL,TOD,CAL,STE),(JOB,PAC,SAN,UNI)),
    'rodadas':(
        (('2026-07-11',PEN,JOT,2,0),('2026-07-11',SAN,PAC,1,1),
         ('2026-07-11',JOB,UNI,2,1),('2026-07-11',VEN,RC8,3,1),('2026-07-11',GEN,EST,1,2),
         ('2026-07-12',PAL,TOD,4,1),('2026-07-12',INT,HAC,0,0),('2026-07-12',CAL,STE,2,0)),
        (('2026-07-18',HAC,GEN,2,2),('2026-07-18',PAC,JOB,0,0),('2026-07-18',UNI,SAN,0,3),
         ('2026-07-19',TOD,CAL,2,1),('2026-07-19',RC8,PEN,2,4),('2026-07-19',EST,INT,2,1),
         ('2026-07-19',JOT,VEN,1,1),('2026-07-19',STE,PAL,1,4)),
        (('2026-07-23',RC8,JOT,0,2),('2026-07-23',GEN,INT,2,5),('2026-07-23',STE,TOD,0,7),
         ('2026-07-26',UNI,PAC,1,3),('2026-07-26',SAN,JOB,1,3),('2026-07-26',HAC,EST,2,1),
         ('2026-07-26',PAL,CAL,2,1),('2026-07-26',VEN,PEN,3,1)),
    ),
    'fases':(
        ('2026-08-02',None,(1,514,257,770,513,2,769,258)),
        ('2026-08-09',None,(32769,32770,32771,32772)),
        ('2026-08-16',None,(32769,32770)),
    ),
    'decisivos':(
        (VEN,TOD,1,2,0,0),(EST,PAC,4,3,0,0),(PAL,PEN,2,0,0,0),(JOB,HAC,0,3,0,0),
        (TOD,EST,1,1,1,4),(PAL,HAC,1,1,3,1),(EST,PAL,1,3,0,0),
    ),
}

CITY,TORI,SAR,ANT,VHA,GEM,DIE,SAS=range(79878,79886)
PERLA_CAMPO=(RC8,CAL,CITY,TORI,SAR,ANT,VHA,GEM,DIE,SAS)
PERLA_SEXTA=((SAS,VHA,6,0),(RC8,DIE,4,1),(CITY,TORI,4,0),(CAL,SAR,1,0),(ANT,GEM,1,1))


def rodizio_distrital():
    """Mantém os cinco confrontos conhecidos e completa o turno de referência."""
    fila=list(range(10));rodadas=[]
    for _ in range(9):
        rodadas.append(list(zip(fila[:5],reversed(fila[5:]),strict=True)))
        fila=[fila[0],fila[-1],*fila[1:-1]]
    ids={}
    for (i,j),(a,b,*_) in zip(rodadas[5],PERLA_SEXTA,strict=True):
        ids[i],ids[j]=a,b
    rank={c:i for i,c in enumerate(PERLA_CAMPO)}
    for i,rodada in enumerate(rodadas):
        d=(date(2026,4,25)+timedelta(days=7*i)).isoformat()
        if i==5:
            yield tuple((d,*j) for j in PERLA_SEXTA)
        else:
            jogos=[]
            for k,(a,b) in enumerate(rodada):
                h,f=(ids[b],ids[a]) if (i+k)%2 else (ids[a],ids[b])
                jogos.append((d,h,f,2 if rank[h]<rank[f] else 0,2 if rank[f]<rank[h] else 0))
            yield tuple(jogos)


LA_PERLA={
    'nome':'La Perla','cid':851,'rid':63020,'campo':list(PERLA_CAMPO),
    'novos':tuple(zip(range(79878,79886),(
        'Callao City Club','Carlos E. Tori','FC Sarita Colonia','San Antonio FC',
        'Vhayer Club','Gema FC','El Diez FC','SASV',
    ),('La Perla',)*8,strict=True)),
    'fontes':['https://prensachalaca.com/deportes/copa-peru-resultados-fecha-6-la-perla/',*FONTES[:2],
              'https://www.localgymsandfitness.com/PE/Callao/100683689077029/Club-Calidad-Porte%C3%B1a'],
    'rodadas':tuple(rodizio_distrital()),'distrital':(63019,2),
}
