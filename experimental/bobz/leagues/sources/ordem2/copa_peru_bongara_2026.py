"""Vagas provinciais de Bongará para a etapa departamental de Amazonas."""
from copa_peru_amazonas_2026 import COM, VAL

BUR,SAN,MUN=range(80057,80060)
UIT,LFR,SRO=range(80192,80195)
FLORIDA={
    'nome':'Florida','codigo':'PERU_DIST_FLORIDA','cid':880,'rid':63071,
    'distrital':(63042,2),'salto_provincial':False,'campo':[BUR,UIT,LFR,SRO],
    'novos':[(UIT,'Unión Interandino','Florida'),(LFR,'Lolo Fernández de Florida','Florida'),
             (SRO,'Huracán Santa Rosa de Florida','Florida')],
    'rodadas':(
        (('2026-03-22',LFR,SRO,6,3),('2026-03-22',UIT,BUR,1,2)),
        (('2026-03-29',LFR,UIT,1,2),('2026-03-29',SRO,BUR,1,5)),
        (('2026-04-05',UIT,SRO,3,3),('2026-04-05',BUR,LFR,3,2)),
    ),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=distrital&liga=florida',
        'https://sqala.tv/actualidad/copa-peru-resultados-de-la-jornada-del-22-de-marzo',
        'https://www.sqala.tv/deportes/copa-peru-2026/7344eb3a-e7ab-4af9-82d5-df4924a280d6',
        'https://fpf.org.pe/wp-content/uploads/2026/06/REGLAMENTO-COPA-PERU-2026.pdf',
    ],
    'projecoes':[
        'FC Burgos reutiliza o cadastro da provincial e ganhou a vaga com nove pontos. '
        'A troca de inscrição preserva as demais rotas de Bongará.',
        'Lolo Fernández e Huracán Santa Rosa descem sob o art. 6, sujeito à homologação local.',
    ],
}
FICHA_JAZAN='https://www.sqala.tv/deportes/equipo/76e39e0f-619b-42d8-9882-a43421f26709'
PLANTEL_JAZAN=(
    (range(1),('Diego Sánchez','Paul Valle')),
    (range(1,5),('Juan Yamoca','Jhan Graña','Manolo Castillo','Nixon Zavaleta','Luis Cueva')),
    (range(5,11),('Emerson Santos','Alex Santillan','Roiler Trujillo','Nixon Loja',
                  'Heber Chuquimbalqui','Jhan Chuquimbalqui')),
    (range(11,13),('José Gómez','Jorge Santillán','Jorhdan Vallejos','Alexander Torrejon')),
)
DCA,GOC,SHI,UNJ=range(80178,80182)
JAZAN={
    'nome':'Jazán','codigo':'PERU_DIST_JAZAN','cid':875,'rid':63057,'pernas':1,
    'mandos_fixos':True,'distrital_final':(63042,4,0),'salto_provincial':False,
    'campo':[MUN,COM,GOC,DCA,SHI,UNJ],
    'novos':[(DCA,'Deportivo Cultural','Jazán'),(GOC,'AD Gocta','Jazán'),
             (SHI,'Shipasbamba','Shipasbamba'),(UNJ,'AD Unión de Jazán','Jazán')],
    'grupos':((COM,GOC,UNJ),(MUN,DCA,SHI)),
    'rodadas':(
        (('2026-03-01',COM,GOC,4,0),('2026-03-01',MUN,SHI,2,1)),
        (('2026-03-08',UNJ,GOC,1,6),('2026-03-08',MUN,DCA,5,3)),
        (('2026-03-15',COM,UNJ,6,0),('2026-03-15',SHI,DCA,0,1)),
    ),
    'fases':(('2026-03-22','2026-03-29',(1,258,2,257)),
             ('2026-04-19',None,(0x8001,0x8002))),
    'decisivos':((DCA,COM,0,6,0,0),(COM,DCA,5,0,0,0),
                 (MUN,GOC,2,1,0,0),(GOC,MUN,0,2,0,0),
                 (COM,MUN,1,1,4,5)),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=distrital&liga=jazan',
        'https://www.sqala.tv/deportes/copa-peru-2026/ccac29c3-400b-4cf9-8fdf-c5e7133ddc3f',
        'https://sqala.tv/actualidad/copa-peru-resultados-de-la-jornada-29-de-marzo',
    ],
    'projecoes':[
        'A final dá o título ao Municipal Jazán por 5–4 nos pênaltis. O Municipal entra com dispensa '
        'na primeira fase de Bongará, enquanto Unión Comercial ocupa a outra entrada de Jazán.',
        'O descenso usa as duas últimas campanhas da primeira fase conforme o art. 6. '
        'O critério local fica sujeito à confirmação das bases.',
    ],
}
BONGARA={
    'nome':'Bongará','codigo':'PERU_PROV_BONGARA','cid':865,'rid':63042,'pernas':2,
    'direto':True,'mandos_fixos':True,'provincial':(63023,5,7),
    'campo':[COM,VAL,BUR,SAN,MUN],
    'novos':[(BUR,'FC Burgos','Bongará'),(SAN,'FC San Martín','Bongará'),
             (MUN,'Municipal Jazán','Jazán')],
    'fases':(
        ('2026-05-10','2026-05-17',(2,3,1,4)),
        ('2026-05-31','2026-06-14',(0x8002,5,0x8001,0xb001)),
        ('2026-06-17',None,(0x8001,0x8002)),
    ),
    'decisivos':(
        (BUR,VAL,0,3,0,0),(VAL,BUR,7,0,0,0),
        (SAN,COM,0,2,0,0),(COM,SAN,7,0,0,0),
        (MUN,COM,1,5,0,0),(COM,MUN,3,2,0,0),
        (SAN,VAL,2,1,0,0),(VAL,SAN,4,0,0,0),
        (COM,VAL,1,0,0,0),
    ),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=provincial&liga=bongara',
        'https://www.sqala.tv/deportes/copa-peru-2026/1a6d5fe3-e9bf-420e-9dfc-8ae4a08eeac6',
        'https://www.sqala.tv/actualidad/copa-peru-2026-estos-son-los-doce-equipos-que-disputaran-la-etapa-departamental-de-amazonas',
    ],
    'projecoes':[
        'A grade preserva os nove confrontos de Bongará. O melhor perdedor por campanha '
        'reproduz a segunda vaga de FC San Martín e Municipal Jazán entra na segunda fase, como em 2026.',
        'Os finalistas ocupam as duas inscrições de Bongará no campo de Amazonas. '
        'A escolha do repescado em campanhas futuras aguarda o boletim de bases locais.',
    ],
}
