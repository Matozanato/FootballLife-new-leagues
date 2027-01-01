"""Loreto: quatro grupos, desempate em Requena e quadrangular final."""
from copa_peru_clubes import IDS

NAC,UNA=IDS['Atlético Nacional de Iquitos'],IDS['UNAP']
LOL,CER,AYA,DIN,ACU,TRO,CAB,BAR,GAM,TAR,MERV,UGA=range(80106,80118)

LORETO={
    'nome':'Loreto','cid':869,'rid':63046,'pernas':1,
    'campo':[NAC,UNA,*range(80106,80118)],
    'novos':list(zip(range(80106,80118),(
        'EF Lolo Fernández','FC Cerro Escalera','Athletic Fútbol Ayahuasca','AFC Dinamo','ACUDECANA',
        'Municipal de Trompeteros','Municipal Caballococha','CSJ Barrio Bajo','Gambeta AFC',
        'AD Tarapacá','Manuel Enrique Rojas Vela','CD Alfonso Ugarte',
    ),(
        'Alto Amazonas','Alto Amazonas','Datem del Marañón','Datem del Marañón','Nauta',
        'Trompeteros','Caballococha','Requena','Requena','Requena','Ucayali','Ucayali',
    ),strict=True)),
    'grupos':((UNA,LOL,AYA,ACU),(CER,DIN,TRO),(NAC,BAR,GAM,MERV),(TAR,UGA,CAB)),
    'rodadas':tuple(tuple((d,*j) for j in jogos) for d,jogos in (
        ('2026-07-12',((AYA,UNA,0,1),(ACU,LOL,0,2),(DIN,TRO,3,3),
                       (TAR,UGA,1,1),(BAR,NAC,1,9),(GAM,MERV,2,1))),
        ('2026-07-15',((AYA,LOL,0,2),(DIN,CER,0,2),(ACU,UNA,0,1),
                       (TAR,CAB,4,2),(BAR,MERV,0,0),(GAM,NAC,0,2))),
        ('2026-07-19',((AYA,ACU,0,0),(TRO,CER,1,4),(UNA,LOL,1,0),
                       (GAM,BAR,0,0),(NAC,MERV,4,1),(CAB,UGA,0,3))),
    )),
    'liga_final':63047,'grupo_final':(513,257,1,0x8301),
    'desempate_grupo':True,
    'fases':(('2026-07-22',None,(769,770)),),
    'decisivos':((UGA,TAR,0,1,0,0),),
    'rodadas_finais':(
        (1,'2026-07-25',NAC,CER,1,0),(1,'2026-07-25',UNA,TAR,1,1),
        (2,'2026-07-29',UNA,CER,0,0),(2,'2026-07-29',NAC,TAR,2,1),
        (3,'2026-08-01',TAR,CER,1,4),(3,'2026-08-01',UNA,NAC,2,0),
    ),
    'fontes':[
        'https://www.gob.pe/institucion/munidatemdelmaranon/noticias/1408612-datem-del-maranon-se-prepara-para-recibir-la-etapa-departamental-de-la-copa-peru-2026',
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Loreto',
        'https://www.futbolperuano.com/copa-peru/noticias/el-fixture-oficial-y-completo-de-la-etapa-nacional-del-torneo-del-futbol-macho-596524',
    ],
    'projecoes':[
        'Foi usado o campo efetivamente publicado nos grupos, que inclui Barrio Bajo. '
        'O quadro preliminar listava Municipal de San Pablo em seu lugar.',
        'O replay usa 0–0 de controle nas três partidas sem placar. Nenhuma altera o líder do grupo.',
        'O programa de Requena previa Tarapacá–Alfonso Ugarte como jogo extra; o placar ficou sem confirmação. '
        'O ensaio usa vitória 1–0 de Tarapacá como controle. A carreira projeta a janela de 22/07 '
        'e só joga a partida se os dois primeiros do grupo terminarem com os mesmos pontos.',
    ],
}
