"""Referência de Pasco, das três séries preliminares ao triangular."""
from copa_peru_clubes import IDS

TIR,PEP=IDS['Sociedad Tiro N.° 28'],IDS['Academia de Fútbol Pepe']
TAM,MUN,IND,UDY=range(79936,79940)

PASCO={
    'nome':'Pasco','cid':856,'rid':63025,'pernas':2,'mandos_fixos':True,'direto':True,
    'campo':[TIR,PEP,TAM,MUN,IND,UDY],
    'novos':[(TAM,'AD Tambo Huaraucaca','Tinyahuarco'),(MUN,'Municipal de Santa Ana','Santa Ana de Tusi'),
             (IND,'Industrias Jr. FC','Villa Rica'),(UDY,'UDY de Yanahuanca','Yanahuanca')],
    'fontes':[
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Pasco',
        'https://www.futbolperuano.com/copa-peru/noticias/copa-peru-2026-sociedad-tiro-28-y-academia-pepe-clasificaron-a-la-etapa-nacional-por-pasco-596425',
        'https://ahora.com.pe/deportes/tiro-28-conquista-el-titulo-pasqueno',
    ],
    'fases':(('2026-07-19','2026-07-25',(1,5,2,6,4,3)),),
    'decisivos':(
        (IND,TIR,1,1,0,0),(TIR,IND,6,0,0,0),
        (UDY,PEP,0,3,0,0),(PEP,UDY,2,0,0,0),
        (TAM,MUN,2,2,0,0),(MUN,TAM,0,2,0,0),
    ),
    'liga_final':63026,
    'rodadas_finais':(
        (1,'2026-08-02',TIR,PEP,12,0),
        (2,'2026-08-09',PEP,TAM,1,0),
        (3,'2026-08-16',TIR,TAM,2,0),
    ),
    'projecoes':[
        'As voltas da preliminar usam 25/07 como data nominal. Duas foram disputadas em 26/07.',
        'O triangular recebe os três vencedores. Para placares futuros em empate total, '
        'as séries usam pênaltis e a classificação final aguarda a definição indicada pela liga.',
    ],
}
