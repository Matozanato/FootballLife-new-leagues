"""Referência de Ucayali, das quatro séries ao quadrangular."""
from copa_peru_clubes import IDS

BAN,MUN=IDS['Deportivo Bancos'],IDS['Deportivo Municipal de Atalaya']
DOS,PAZ,REA,SAT,GRA,PEN=range(79940,79946)

UCAYALI={
    'nome':'Ucayali','cid':857,'rid':63027,'pernas':2,'mandos_fixos':True,'direto':True,
    'campo':[BAN,MUN,DOS,PAZ,REA,SAT,GRA,PEN],
    'novos':[(DOS,'Dos de Mayo','Puerto Inca'),(PAZ,'CSD La Paz','Puerto Inca'),
             (REA,'Real Buenos Aires','Padre Abad'),(SAT,'FC Nuevo Satipo','Padre Abad'),
             (GRA,'Miguel Grau de Atalaya','Atalaya'),(PEN,'La Peña de los Viernes','Coronel Portillo')],
    'fontes':[
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Ucayali',
        'https://diarioahora.pe/ucayali/deportes-pucallpa/bancos-y-municipal-avanzan-a-etapa-nacional-copa-peru/',
    ],
    'fases':(('2026-07-19','2026-07-26',(5,1,6,2,3,7,8,4)),),
    'decisivos':(
        (BAN,REA,1,0,0,0),(REA,BAN,3,2,5,6),(MUN,SAT,3,2,0,0),(SAT,MUN,0,6,0,0),
        (GRA,DOS,1,3,0,0),(DOS,GRA,1,2,0,0),(PAZ,PEN,1,1,0,0),(PEN,PAZ,0,1,0,0),
    ),
    'liga_final':63028,
    'rodadas_finais':(
        (1,'2026-08-02',BAN,MUN,2,0),(1,'2026-08-02',DOS,PAZ,2,1),
        (2,'2026-08-09',DOS,MUN,0,1),(2,'2026-08-09',BAN,PAZ,2,0),
        (3,'2026-08-23',MUN,PAZ,3,2),(3,'2026-08-23',DOS,BAN,0,1),
    ),
    'projecoes':[
        'A referência segue as três datas do quadro de resultados e os nove pontos de Bancos '
        'confirmados na última rodada. A prévia de 20/08 chamava a rodada de 23/08 de segunda.',
    ],
}
