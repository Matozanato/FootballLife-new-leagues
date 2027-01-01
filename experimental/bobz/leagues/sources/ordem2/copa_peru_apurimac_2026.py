"""Referência de Apurímac, das séries e da repescagem ao quadrangular."""
from copa_peru_clubes import IDS

MIN,MIG=IDS['Unión Minas de Pamputa'],IDS['Miguel Grau']
HUN,HAL,APU,POC,SAN,PUY,AYE,REJ,SAB,INS,SCM,REA=range(79958,79970)
V=0x8000
R=0xb000


def serie(a,b,x,y,z,w,p=0,q=0):
    return ((a,b,x,y,0,0),(b,a,z,w,p,q))


APURIMAC={
    'nome':'Apurímac','codigo':'PERU_DEP_APURIMAC','cid':859,'rid':63031,'pernas':2,
    'mandos_fixos':True,'direto':True,
    'campo':[MIN,MIG,*range(79958,79970)],
    'novos':tuple(zip(range(79958,79970),(
        'Hungaritos de Cupisa','Halcones del Oro','Sport Apu Wipany','Unión Pocohuanca',
        'San Cristóbal de Anccohuayllo','Puya Raimondi','Sport Ayerve','Real Juventud Huayllaty',
        'Atlético Sabaino','Instituto Apurímac FC','San Cristóbal de Mayhuapata','Real Apurímac FC',
    ),('Cupisa','Ayahuay','Aymaraes','Pocohuanca','Anccohuayllo','Challhuahuacho',
       'Curpahuasi','Huayllaty','Sabaino','Andahuaylas','Mayhuapata','Abancay'),strict=True)),
    'fontes':[
        'https://chaski.pe/detalle/quedaron-definidas-las-llaves-de-la-etapa-departamental-de-la-copa-peru-2026-en-apurimac-2676',
        'https://chaski.pe/detalle/copa-peru-2026-conozca-los-ocho-clasificados-a-la-siguiente-fase-de-la-liga-departamental-de-apurimac-2810',
        'https://en.wikipedia.org/wiki/2026_Ligas_Departamentales_del_Per%C3%BA#Liga_Departamental_de_Apur%C3%ADmac',
        'https://www.chaski.pe/detalle/los-cuatro-grandes-del-futbol-apurimeno-ya-conocen-el-camino-hacia-la-etapa-nacional-2900',
    ],
    'fases':(
        ('2026-06-20','2026-06-27',(1,3,5,4,7,6,9,8,11,10,12,2,14,13)),
        ('2026-07-05','2026-07-11',(V+6,V+3,V+5,V+2,V+7,V+4,V+1,R+1)),
    ),
    'decisivos':(
        *serie(HUN,MIN,0,1,10,1),*serie(HAL,APU,2,2,0,0,4,3),*serie(POC,SAN,2,0,1,0),
        *serie(PUY,AYE,0,0,0,0,3,0),*serie(REJ,SAB,0,1,4,1),
        *serie(MIG,INS,2,0,0,0),*serie(SCM,REA,1,2,6,1),
        *serie(POC,MIG,1,2,3,1),*serie(APU,SAB,1,0,1,3),
        *serie(AYE,REA,0,1,1,0),*serie(SAN,MIN,1,6,13,0),
    ),
    'liga_final':63032,
    'rodadas_finais':(
        (1,'2026-07-18',MIG,APU,2,2),(1,'2026-07-19',REA,MIN,2,3),
        (2,'2026-07-26',MIN,MIG,2,1),(2,'2026-07-26',APU,REA,3,2),
        (3,'2026-08-02',APU,MIN,0,1),(3,'2026-08-02',MIG,REA,4,0),
        (4,'2026-08-09',MIN,APU,3,1),(4,'2026-08-09',REA,MIG,0,1),
        (5,'2026-08-15',REA,APU,0,5),(5,'2026-08-16',MIG,MIN,3,2),
        (6,'2026-08-22',MIN,REA,6,0),(6,'2026-08-23',APU,MIG,0,0),
    ),
    'projecoes':[
        'Apurímac usa os sete vencedores e a melhor campanha entre os eliminados como referência. '
        'O critério reproduz os oito clubes publicados, inclusive San Cristóbal de Anccohuayllo. '
        'Os quatro pontos publicados para os vencedores nos pênaltis ainda precisam de bases assinadas.',
        'Os placares das duas disputas de pênaltis vêm do quadro de séries. '
        'As fases eliminatórias agrupam mandos no primeiro dia de cada rodada. O quadrangular preserva as datas por jogo.',
    ],
}
