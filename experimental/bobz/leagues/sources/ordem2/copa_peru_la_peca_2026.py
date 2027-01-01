"""Distrital de La Peca, com uma vaga na provincial de Bagua."""
from copa_peru_bagua_2026 import UGA

LUT,FLA,SRO,MAI=range(80480,80484)
LA_PECA={
    'nome':'La Peca','codigo':'PERU_DIST_LA_PECA','cid':895,'rid':63095,'pernas':1,
    'distrital':(63055,2),'salto_provincial':False,'campo':[UGA,LUT,FLA,SRO,MAI],
    'novos':[(LUT,'Luchador Amazonas de La Peca','La Peca'),
             (FLA,'Nueva Florida de La Peca','La Peca'),
             (SRO,'Santa Rosa de La Peca','La Peca'),(MAI,'2 de Mayo de La Peca','La Peca')],
    'rodadas':(
        (('2026-03-15',UGA,LUT,3,0),('2026-03-15',FLA,SRO,0,5)),
        (('2026-03-22',UGA,FLA,5,0),('2026-03-22',SRO,MAI,1,2)),
        (('2026-03-29',MAI,FLA,0,3),('2026-03-29',UGA,SRO,3,1)),
        (('2026-04-05',UGA,MAI,3,0),),
        (('2026-04-08',LUT,FLA,None,None),),
        (('2026-04-12',SRO,LUT,None,None),),
        (('2026-04-19',MAI,LUT,None,None),),
    ),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=distrital&liga=la-peca',
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=provincial&liga=bagua',
        'https://fpf.org.pe/wp-content/uploads/2026/06/REGLAMENTO-COPA-PERU-2026.pdf',
    ],
    'projecoes':[
        'O Alfonso Ugarte fez 12 pontos nos quatro jogos publicados e ocupa a entrada de La Peca em Bagua. '
        'Faltam os três confrontos de Luchador Amazonas. A projeção agenda os três dentro da janela FPF. '
        'Nenhum desfecho deles altera a vaga única. A situação administrativa de Luchador e o descenso local '
        'continuam sem ato localizado. Os quatro clubes novos tiveram fichas consultadas sem plantel publicado.',
    ],
}
