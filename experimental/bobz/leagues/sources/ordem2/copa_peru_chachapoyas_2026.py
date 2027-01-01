"""Apertura, Clausura e final de Chachapoyas em 2026."""
from copa_peru_amazonas_2026 import JPI, SAC

ALI,CIE,VAL,KUE=range(80060,80064)
BASE='https://www.sqala.tv/deportes/equipo/'
FICHAS={
    ALI:'62e28b80-f228-4506-8e6f-f9d8242338a6',CIE:'034609fd-275b-4fef-bcfc-27ef0cec9e5c',
    VAL:'be89587c-d03b-49a6-85ce-8a08a375df67',KUE:'3a10b908-10aa-46dd-aa11-00ecaaa3c9e1',
}
ELENCOS={
    ALI:(
        'Nilmar Yoplac Maicelo|Jethsler Vega Hidalgo',
        'Genderson Pierola Collazos|Fernando Damacen Vargas|Hitler Mayta Mori|Jhojan Orosco Chuquipiondo|Meiner Meza Maicelo|Nilser Oc Santillan|Gean Quiroz Chavez',
        'Ener Puerta Salon|Jhon Asamat Tukup|Stiven Villanueva Escobedo|Luis Mendoza Lapiz|Elmer Damacen Vargas|Josue Nodre Culqui|Leonel Arteaga Cueva|Gilberth Diaz Chavez|Jose Torrejon Castillo|Rommel Rojas Vizcardo',
        'Dany Bustamante Mego|Jhair Cieza Villanueva|Alvaro Zubiate Herrera|Junior Naragkas Mashingash',
    ),
    CIE:(
        'Jorge Galoc Galoc|Artemio Caro Lopez',
        'Roger Cabrejos Zavaleta|Ronner Guerra Gutierrez|Frank Huamalca Calampa|Einer Fernandez Guevara|Diego Lopez Guiop|Anthony Valle Damacen|Gitner Culqui Guiop',
        'Carlos Yoplac Caja|Jhonatan Alvarado Chavez|Cristian Checan Mas|Franco Fortunio Tafur|Jilmer Huaman Culqui|Sergio Briones Alvarado|Jesus Huamalca Calampa|Jheferson Arevalo Chavez',
        'Lenin Manosalva Ventura|Julio Vasquez Mego|Jhans Chauca Vasquez|Fabio Zapata Guadalupe|Marc Gomez Mori|Carlos Vasquez Mego',
    ),
    VAL:(
        'Jhonatan Alva Guelac|Gerald Mirano Cruz',
        'Neiser Huaman Gonzales|Sebastián Revilla Rojas|Juan Santiago Mendoza|Luis Zubiate Melendez|Jherson Ramos Chuqui|Frank Maldonado Chavez|Jamil Soroe Tuesta',
        'Arley Villanueva Castañeda|Jhampier Guerra Vela|Fredy Portocarrero Guadalupe|Neyson Espinoza Carranza|Frank Villegas García|Patrick Vigo Inga|Mathias Valqui Pardo|Jhames Hurtado Diaz',
        'Jhonatan Puscan Rojas|Harley Chavez Mestanza|Cristhian Díaz Bustamante|Anderson Llaja Soto|Lenin Torrejon Laban|Alex Vasquez Vargas',
    ),
    KUE:(
        'Miguel Sanchez Vergaray|Ricardo Flores Huaman',
        'Yoan Cruz Jaimes|Robert Arevalo Calle|Piero Muñoz Lovato|Aldair Saucedo Tinoco|Christiam Molla Melendez|Sixto Guelac Santillan|Breidy Huaman Rojas',
        'Jhair Huaman Rojas|Diego Paz Mendoza|Rafael Guelac Santillan|Julio Castro Gonzales|Alex Herrera Tafur|Leoncio Aguilar Sancho|Ronaldo Vargas Zabaleta|Hector Terrones Portocarrero',
        'Aaron Areválo Calle|Luis Chapa Rodriguez|Jhony Melendez Vargas|Harold Vasquez Vasquez|Miuler Bardales Diaz|Wilmer Mondoñedo Puerta',
    ),
}

CHACHAPOYAS={
    'nome':'Chachapoyas','cid':866,'rid':63043,'pernas':2,'mandos_fixos':True,
    'distrital_final':(63023,1,0),
    'campo':[JPI,SAC,ALI,VAL,CIE,KUE],
    'novos':[(k,n,'Chachapoyas') for k,n in ((ALI,'Alianza'),(CIE,'Cienciano'),(VAL,'Valqui Sports'),(KUE,'Atlético Kuélap'))],
    'atletas':{k:[{'nome':n,'posicao':p,'fonte':BASE+FICHAS[k]}
                  for p,nomes in zip((0,1,5,12),listas,strict=True) for n in nomes.split('|')]
               for k,listas in ELENCOS.items()},
    'grupos':((JPI,SAC,ALI,VAL,CIE,KUE),),
    'rodadas':tuple(tuple((d,*j) for j in jogos) for d,jogos in (
        ('2026-03-01',((CIE,KUE,1,3),(JPI,VAL,4,0),(SAC,ALI,2,1))),
        ('2026-03-08',((CIE,VAL,0,0),(KUE,ALI,1,4),(JPI,SAC,4,2))),
        ('2026-03-15',((CIE,ALI,4,2),(VAL,SAC,0,4),(KUE,JPI,1,6))),
        ('2026-03-22',((VAL,KUE,3,1),(CIE,SAC,0,4),(ALI,JPI,1,9))),
        ('2026-03-29',((ALI,VAL,4,1),(SAC,KUE,5,0),(CIE,JPI,0,3))),
        ('2026-04-02',((KUE,CIE,1,3),(VAL,JPI,3,5),(ALI,SAC,1,1))),
        ('2026-04-05',((ALI,CIE,4,1),(SAC,VAL,2,0),(JPI,KUE,14,0))),
        ('2026-04-19',((KUE,VAL,5,6),(SAC,CIE,3,0),(JPI,ALI,2,1))),
        ('2026-04-26',((VAL,ALI,2,3),(KUE,SAC,1,8),(JPI,CIE,4,0))),
        ('2026-05-03',((VAL,CIE,2,0),(ALI,KUE,7,2),(SAC,JPI,5,0))),
    )),
    'fases':(('2026-05-09',None,(0x3001,0x2001)),),
    'decisivos':((SAC,JPI,1,2,0,0),),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=distrital&liga=chachapoyas',
        'https://www.sqala.tv/deportes/copa-peru-2026/ba07559f-e196-4d02-927d-6afebe3c4303',
        'https://clubsachapuyos.com.pe/noticias/deportivo/csdc-sachapuyos-campeon-clausura-etapa-distrital-2026',
        'https://www.sqala.tv/actualidad/copa-peru-2026-estos-son-los-doce-equipos-que-disputaran-la-etapa-departamental-de-amazonas',
    ],
    'projecoes':[
        'A dispensa provincial ocorreu em Chachapoyas em 2026. Os dois finalistas ocupam as vagas da cidade em Amazonas.',
        'A prova usa a final de 09/05 para ordenar as vagas. Se o mesmo clube vencer os dois turnos, '
        'a candidata usa o melhor clube distinto no acumulado como outro finalista, até publicação das bases locais.',
        'A classificação dos dois últimos usa a campanha acumulada dos turnos.',
    ],
}
