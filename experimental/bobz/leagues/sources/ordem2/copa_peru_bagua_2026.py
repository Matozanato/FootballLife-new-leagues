"""Dois grupos e final provincial de Bagua para a etapa de Amazonas."""
from copa_peru_amazonas_2026 import COP, PED

UGA,COM,AVE,ARA=range(80174,80178)
UNI,CAR,TUP,LLU,COR,EST=range(80186,80192)
COPALLIN={
    'nome':'Copallín','codigo':'PERU_DIST_COPALLIN','cid':877,'rid':63059,'pernas':1,
    'distrital_final':(63055,4,0),'salto_provincial':False,
    'campo':[AVE,COP,UNI,CAR,TUP,LLU,COR,EST],
    'novos':[(tid,nome,'Copallín') for tid,nome in ((UNI,'Universitario'),(CAR,'Santa Carmelita'),
             (TUP,'Túpac Amaru'),(LLU,'Lluhuana FC'),(COR,'Sport Corinthias'),(EST,'Estrella Roja'))],
    'grupos':((UNI,AVE,CAR,TUP),(LLU,COP,COR,EST)),
    'rodadas':tuple(tuple((d,*j) for j in jogos) for d,jogos in (
        ('2026-02-22',((TUP,CAR,1,2),(UNI,AVE,2,1),(LLU,COP,5,3),(COR,EST,3,0))),
        ('2026-03-01',((AVE,TUP,5,3),(UNI,CAR,6,2),(LLU,EST,2,1),(COP,COR,5,2))),
        ('2026-03-08',((CAR,AVE,2,4),(TUP,UNI,0,6),(EST,COP,0,3),(LLU,COR,6,1))),
    )),
    'liga_final':63060,'grupo_final':(258,2,1,257),
    'rodadas_finais':(
        (1,'2026-03-15',COP,AVE,1,4),(1,'2026-03-15',UNI,LLU,0,0),
        (2,'2026-03-22',COP,LLU,4,2),(2,'2026-03-22',UNI,AVE,2,2),
        (3,'2026-03-29',LLU,AVE,2,3),(3,'2026-03-29',COP,UNI,3,2),
    ),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=distrital&liga=copallin',
        'https://sqala.tv/actualidad/copa-peru-resultados-de-la-jornada-29-de-marzo',
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=provincial&liga=bagua',
    ],
    'projecoes':[
        'Os dois primeiros de cada grupo entram no quadrangular. Novo Aventurero e Sport Copallín '
        'terminam com sete e seis pontos, nas duas vagas de Copallín para a provincial.',
        'O descenso usa o quadro geral da fase inicial como projeção sob o art. 6. Falta a homologação local.',
    ],
}

BAGUA={
    'nome':'Bagua','codigo':'PERU_PROV_BAGUA','cid':873,'rid':63055,'pernas':2,
    'mandos_fixos':True,'provincial':(63023,3,2),
    'campo':[COP,PED,UGA,COM,AVE,ARA],
    'novos':[(UGA,'Alfonso Ugarte de La Peca','La Peca'),(COM,'Deportivo Comerciantes de Bagua','Bagua'),
             (AVE,'Nuevo Aventurero','Imaza'),(ARA,'Unión Aramango','Aramango')],
    'grupos':((COP,UGA,COM),(PED,AVE,ARA)),
    'rodadas':(
        (('2026-04-26',COP,UGA,4,4),('2026-04-26',PED,AVE,5,1)),
        (('2026-05-03',UGA,COM,1,2),('2026-05-03',AVE,ARA,2,5)),
        (('2026-05-10',COM,COP,1,2),('2026-05-10',ARA,PED,0,3)),
        (('2026-05-17',UGA,COP,1,4),('2026-05-17',AVE,PED,0,4)),
        (('2026-05-24',COM,UGA,6,1),('2026-05-24',ARA,AVE,10,0)),
        (('2026-05-31',COP,COM,3,0),('2026-05-31',PED,ARA,2,1)),
    ),
    'fases':(('2026-06-14',None,(257,1)),),
    'decisivos':((PED,COP,0,0,3,4),),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=provincial&liga=bagua',
        'https://www.sqala.tv/deportes/copa-peru-2026/2c6be198-fff2-4abe-8187-e46cbbbcc577',
        'https://www.sqala.tv/actualidad/copa-peru-2026-estos-son-los-doce-equipos-que-disputaran-la-etapa-departamental-de-amazonas',
    ],
    'projecoes':[
        'Em 2026 os líderes jogaram a final única. Sport Copallín venceu por 4–3 nos pênaltis '
        'e o Pedagógico também avançou. Os dois reutilizam os cadastros departamentais. '
        'Os demais clubes voltam à liga de origem.',
    ],
}
