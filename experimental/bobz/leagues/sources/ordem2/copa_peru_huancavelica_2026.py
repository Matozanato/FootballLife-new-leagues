"""Três vencedores e o melhor eliminado no quadrangular de Huancavelica."""
from copa_peru_clubes import IDS

MAC,HER=IDS['Sport Machete'],IDS['Heraldos Negros']
DIA,AGU,ADH,SAN=79729,80000,80001,80002

HUANCAVELICA={
    'nome':'Huancavelica','cid':861,'rid':63035,'pernas':2,
    'mandos_fixos':True,'direto':True,
    'campo':[MAC,HER,DIA,AGU,ADH,SAN],
    'novos':[(AGU,'Sport Águila','Angaraes'),
             (ADH,'ADHES','Acobamba'),(SAN,'San Martín de Mayunmarca','Mayunmarca')],
    'fases':(('2026-06-28','2026-07-05',(3,4,6,2,1,5)),),
    'decisivos':(
        (AGU,DIA,2,3,0,0),(DIA,AGU,2,1,0,0),
        (HER,SAN,7,0,0,0),(SAN,HER,1,2,0,0),
        (ADH,MAC,0,3,0,0),(MAC,ADH,10,2,0,0),
    ),
    'liga_final':63036,'repescado_slot':2,
    'rodadas_finais':(
        (1,'2026-07-11',DIA,HER,3,3),(1,'2026-07-12',AGU,MAC,0,3),
        (2,'2026-07-19',MAC,DIA,3,2),(2,'2026-07-19',HER,AGU,6,1),
        (3,'2026-07-25',HER,MAC,2,3),(3,'2026-07-26',AGU,DIA,2,6),
        (4,'2026-08-02',DIA,AGU,6,2),(4,'2026-08-02',MAC,HER,2,2),
        (5,'2026-08-09',HER,DIA,3,0),(5,'2026-08-09',MAC,AGU,5,0),
        (6,'2026-08-15',DIA,MAC,1,5),(6,'2026-08-16',AGU,HER,0,2),
    ),
    'fontes':[
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Huancavelica',
        'https://www.futbolperuano.com/copa-peru/noticias/el-primer-clasificado-de-huancavelica-a-la-etapa-nacional-de-la-copa-peru-2026-595602',
        'https://www.futbolperuano.com/copa-peru/noticias/el-fixture-oficial-y-completo-de-la-etapa-nacional-del-torneo-del-futbol-macho-596524',
    ],
    'projecoes':[
        'O melhor perdedor por pontos, saldo e gols marcados reproduz Sport Águila em 2026. '
        'O critério de repescagem para campanhas futuras aguarda publicação das bases departamentais.',
        'O replay usa Heraldos 3–0 Diablos, conforme a notícia local. O índice registra 4–0; '
        'os dois placares preservam o campeão Machete e o vice Heraldos.',
    ],
}
