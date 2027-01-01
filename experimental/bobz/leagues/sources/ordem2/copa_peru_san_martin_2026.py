"""Tabela inicial e mata-mata de referência de San Martín."""
from copa_peru_clubes import IDS

SHA,HUA=IDS['Shanao FC'],IDS['Sport Huaja']
CAR,PIS,PAM,MER,TAR,ORI,PIC,BAR,SAN,RIV,ALT,AWA,EST,CUZ,VIV,OSP=range(79900,79916)
TABELA=(CAR,PIS,PAM,MER,TAR,ORI,PIC,BAR,SAN,HUA,SHA,RIV,ALT,AWA,EST,CUZ,VIV,OSP)


def serie(a,b,x,y,z,w,p=0,q=0):
    return (a,b,x,y,0,0),(b,a,z,w,p,q)


SAN_MARTIN={
    'nome':'San Martín','cid':853,'rid':63022,'campo':[SHA,HUA,*range(79900,79916)],
    'codigo':'PERU_DEP_SAN_MARTIN','grupos':(TABELA,),'pernas':2,
    'novos':tuple(zip(range(79900,79916),(
        'FC Carhuapoma','Real Piscoyacu','Unión Pamashto','Defensor La Merced','Oriente Tarapoto',
        'CSD Oriente','Unión Picota','AF Barcelona','Santa Marta','CD Rivata','Alto Mayo',
        'Atlético Awajun','Estudiantes de Ingeniería','Unión Cuzco','Defensor Viveres','Oriental Sporting',
    ),('Bellavista','Piscoyacu','Lamas','Juanjuí','Tarapoto','Tarapoto','Picota','Picota',
       'El Dorado','Rioja','Moyobamba','Rioja','Moyobamba','Bellavista','Juanjuí','Saposoa'),strict=True)),
    'fontes':[
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_San_Mart%C3%ADn',
        'https://en.wikipedia.org/wiki/2026_Ligas_Departamentales_del_Per%C3%BA#Liga_Departamental_de_San_Mart%C3%ADn',
        'https://www.youtube.com/watch?v=ifZ1XLsTd2w',
        'https://diariovoces.com.pe/sport-huaja-y-shanao-fc-se-enfrentan-en-la-etapa-nacional-de-la-copa-peru-2026/',
    ],
    'rodadas':(
        tuple(('2026-06-28',*j) for j in (
            (AWA,ALT,1,1),(EST,PAM,3,3),(SHA,RIV,1,1),(SAN,TAR,0,2),(PIC,HUA,0,1),
            (ORI,BAR,1,2),(CAR,OSP,4,0),(PIS,VIV,3,1),(MER,CUZ,0,0))),
        tuple(('2026-07-04',*j) for j in (
            (ALT,AWA,0,0),(PAM,EST,1,0),(RIV,SHA,1,1),(TAR,SAN,3,4),(HUA,PIC,0,2),
            (BAR,ORI,2,4),(OSP,CAR,0,1),(VIV,PIS,1,1),(CUZ,MER,0,1))),
    ),
    'fases':(
        ('2026-07-11','2026-07-18',(15,2,16,1,12,5,14,3,10,7,11,6,13,4,8,9)),
        ('2026-07-26','2026-08-02',(32771,32770,32773,32772,32774,32769,32776,32775)),
        ('2026-08-09','2026-08-16',(32770,32769,32771,32772)),
        ('2026-08-23',None,(32769,32770)),
    ),
    'decisivos':(
        *serie(EST,PIS,0,1,0,1,3,2),*serie(CUZ,CAR,0,1,3,0),*serie(RIV,TAR,2,1,5,3),
        *serie(AWA,PAM,2,1,3,0),*serie(HUA,PIC,0,0,0,1),*serie(SHA,ORI,3,2,0,2),
        *serie(ALT,MER,0,1,2,1),*serie(BAR,SAN,5,1,1,1),
        *serie(TAR,CAR,4,0,0,0),*serie(HUA,PAM,0,0,1,3),
        *serie(SHA,PIS,1,0,1,3),*serie(BAR,MER,3,1,5,1),
        *serie(HUA,TAR,2,0,1,3),*serie(SHA,MER,1,1,1,2),(HUA,SHA,0,2,0,0),
    ),
}
