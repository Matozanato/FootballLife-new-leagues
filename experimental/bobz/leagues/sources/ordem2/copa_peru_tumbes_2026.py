"""Tumbes em 2026: dois grupos de quatro e quadrangular de turno único."""
from copa_peru_clubes import IDS

PAC,CHU=IDS['Deportivo Pacifico'],IDS['Unión Deportivo Chulucanas']
TAB,UNT,FER,GRA,BOL,ACA=range(80003,80009)

TUMBES={
    'nome':'Tumbes','cid':862,'rid':63037,'pernas':1,
    'campo':[PAC,CHU,TAB,UNT,FER,GRA,BOL,ACA],
    'novos':[(TAB,'Sport El Tablazo','Tumbes'),(UNT,'Universidad Nacional de Tumbes','Tumbes'),
             (FER,'Deportivo Ferrocarril','Zarumilla'),(GRA,'Alianza Grau','Contralmirante Villar'),
             (BOL,'Sport Bolognesi','Zarumilla'),(ACA,'BSC Acapulco','Contralmirante Villar')],
    'grupos':((TAB,CHU,FER,GRA),(PAC,UNT,BOL,ACA)),
    'rodadas':(
        (('2026-06-28',GRA,CHU,2,2),('2026-06-28',FER,TAB,0,2),
         ('2026-06-28',PAC,UNT,1,1),('2026-06-28',BOL,ACA,3,1)),
        (('2026-07-05',UNT,ACA,6,1),('2026-07-05',GRA,FER,0,3),
         ('2026-07-05',TAB,CHU,5,0),('2026-07-05',PAC,BOL,3,2)),
        (('2026-07-12',ACA,PAC,1,2),('2026-07-12',FER,CHU,0,1),
         ('2026-07-12',TAB,GRA,4,4),('2026-07-12',UNT,BOL,4,2)),
    ),
    'liga_final':63038,'grupo_final':(257,2,258,1),
    'rodadas_finais':(
        (1,'2026-07-19',PAC,CHU,2,1),(1,'2026-07-19',UNT,TAB,2,3),
        (2,'2026-07-26',UNT,CHU,1,2),(2,'2026-07-26',PAC,TAB,3,0),
        (3,'2026-08-02',UNT,PAC,0,3),(3,'2026-08-02',TAB,CHU,0,3),
    ),
    'fontes':[
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Tumbes',
        'https://www.futbolperuano.com/copa-peru/noticias/deportivo-pacifico-asegura-7-refuerzos-para-etapa-nacional-copa-peru-2026-594865',
        'https://www.youtube.com/watch?v=2KvS47C-LrY',
    ],
    'projecoes':[
        'A rodada final de 02/08 é projetada. A bancada usa os resultados administrativos de 2026 '
        'de UNT e El Tablazo. A carreira agenda as partidas normalmente.',
        'Dois clubes de cada grupo avançam. A banca usa os desempates usuais por campanha '
        'para resultados futuros, sujeitos às bases departamentais.',
    ],
}
