"""Cajamarca em 2026: 28 clubes, dois convites e liguilla de turno único."""
from copa_peru_clubes import IDS

ADA,COM=IDS['ADA Cajabamba'],IDS['El Combe FC']
(PUN,VIN,UTC,TONG,MIL,VIR,TEC,JUV,PIL,CHO,CAR,INT,PAL,BRA,
 OLI,GAL,SAN,ARE,JPM,CHA,ROD,JUA,TEM,SAC,VER,SOL)=range(80009,80035)
V,L=0x8000,0x4000


def serie(a,b,x,y,z,w,p=0,q=0):
    return ((a,b,x,y,0,0),(b,a,z,w,p,q))


CAMPO=[ADA,COM,*range(80009,80035)]
PRIMEIRA=(
    serie(PUN,VIN,1,1,2,2,5,4),serie(UTC,TONG,4,2,4,4),
    serie(MIL,VIR,1,2,4,2),serie(TEC,ADA,0,3,6,1),
    serie(JUV,PIL,3,0,1,4),serie(CHO,CAR,4,1,1,0),
    serie(INT,PAL,0,2,0,0),serie(BRA,OLI,3,1,0,1),
    serie(GAL,SAN,2,3,4,1),serie(ARE,JPM,4,0,2,1),
    serie(CHA,ROD,1,1,4,0),serie(JUA,TEM,2,1,4,1),
    serie(SAC,VER,1,0,2,2),serie(SOL,COM,1,1,5,2),
)
SEGUNDA=(
    serie(VIN,CHO,0,0,1,0),serie(VIR,JUV,1,1,3,0),
    serie(ARE,BRA,5,2,0,0),serie(JUA,COM,2,1,7,0),
    serie(CAR,PAL,1,1,6,1),serie(ROD,SAN,2,4,3,3),
    serie(SAC,UTC,1,0,4,0),serie(TEM,ADA,0,6,7,0),
)
TERCEIRA=(
    serie(CHO,COM,0,0,1,0),serie(ARE,ADA,2,1,3,0),
    serie(JUV,PAL,0,0,3,1),serie(UTC,SAN,2,3,3,0),
)
CAJAMARCA={
    'nome':'Cajamarca','cid':863,'rid':63039,'pernas':2,'direto':True,'mandos_fixos':True,
    'campo':CAMPO,
    'novos':list(zip(range(80009,80035),(
        'Deportivo Punre','CD La Viña','Juvenil UTC','Colonia Tongodina','Defensor Milpo',
        'Virgen del Carmen','Instituto Tecnológico San Marcos','Sport Juventus','Sport Pilsen',
        'Comerciantes Chota','FC San Carlos','AD Internacional','CD Las Palmas','Deportivo Bracamoros',
        'FC Olímpico','Galaxias Club','Sangre del Pueblo','FC Arena Blanca','Independiente JPM',
        'Unión Chacato','Deportivo Rodiopampa','Juvenil San Juan','Unión Tembladera','Sánchez Carrión',
        'Familia Verástegui','ADC Sol Radiante',
    ),(
        'Cajamarca','Cajamarca','Cajamarca','San Miguel','Cajamarca','Celendín','San Marcos',
        'Cajabamba','San Marcos','Chota','Bambamarca','Bambamarca','Chota','Jaén','San Ignacio',
        'San Ignacio','Jaén','Cutervo','Santa Cruz','Santa Cruz','Cutervo','San Pablo',
        'Contumazá','Contumazá','San Pablo','San Miguel',
    ),strict=True)),
    'fases':(
        ('2026-07-05','2026-07-11',tuple(CAMPO.index(k)+1 for jogos in PRIMEIRA for k in jogos[0][1::-1])),
        ('2026-07-18','2026-07-25',(V+6,V+1,V+5,V+3,V+8,V+10,V+14,L+12,
                                    V+7,L+6,V+9,V+11,V+2,V+13,V+4,V+12)),
        ('2026-08-02','2026-08-08',(V+4,V+1,V+8,V+3,V+5,V+2,V+6,V+7)),
    ),
    'decisivos':tuple(j for s in (*PRIMEIRA,*SEGUNDA,*TERCEIRA) for j in s),
    'liga_final':63040,
    'rodadas_finais':(
        (1,'2026-08-16',COM,ADA,0,6),(1,'2026-08-16',PAL,SAN,1,1),
        (2,'2026-08-19',ADA,PAL,2,2),(2,'2026-08-19',SAN,COM,2,3),
        (3,'2026-08-23',COM,PAL,2,2),(3,'2026-08-23',ADA,SAN,1,0),
    ),
    'fontes':[
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Cajamarca',
        'https://en.wikipedia.org/wiki/2026_Ligas_Departamentales_del_Per%C3%BA#Liga_Departamental_de_Cajamarca',
        'https://radioilucan.com/noticias/-atencion-cutervo-tendra-dos-representantes-en-la-siguiente-fase-de-la-copa-peru',
        'https://www.futbolperuano.com/copa-peru/noticias/resultados-de-la-vuelta-de-la-fase-2-de-la-liga-departamental-de-cajamarca-de-copa-peru-2026-593580',
        'https://www.futbolperuano.com/copa-peru/noticias/cuatro-equipos-clasificaron-a-la-liguilla-de-la-liga-departamental-de-cajamarca-en-la-copa-peru-2026-595467',
        'https://www.futbolperuano.com/copa-peru/noticias/ada-cajabamba-se-quedo-con-el-titulo-de-la-liga-departamental-de-cajamarca-597385',
    ],
    'projecoes':[
        'Em 2026, San Carlos e Juvenil San Juan foram convidados. A projeção entrega os convites '
        'aos perdedores das duas séries de origem, preservando 16 clubes e os cruzamentos da referência.',
        'A volta Bracamoros–Arena Blanca foi suspensa. O replay usa 0–0 de controle para testar '
        'a classificação de Arena Blanca, confirmada na fase seguinte. Sport Juventus avançou por W.O.',
        'A abertura das séries usa a primeira data publicada de cada rodada. O replay da fase final '
        'usa os placares da edição e o campo final começa pelos dois classificados nacionais.',
    ],
}
