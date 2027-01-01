"""Referência de 2026 da etapa departamental de Amazonas."""
from copa_peru_clubes import IDS

SAC, JPI = IDS['Deportivo Sachapuyos'], IDS['Juan Pablo II Amazonas']
PED, COP, SFA, COM, BAR, VAL, PAU, SJU, HUA, ANI = range(79916,79926)
ONC,LON,MAR,AMA=range(80182,80186)
SMI,MIR,REN=range(80195,80198)
KAR,UNI,COH,CHO,TIN=range(80441,80446)

LAMUD={
    'nome':'Lámud','codigo':'PERU_DIST_LAMUD','cid':889,'rid':63081,
    'distrital':(63072,0),'salto_provincial':False,
    'campo':[PAU,SJU,KAR,UNI,COH,CHO,TIN],
    'novos':[(KAR,'Sport Karajía','Lámud'),(UNI,'Unión Juvenil','Lámud'),
             (COH,'Cohechán','Lámud'),(CHO,'Chocta FC','Lámud'),(TIN,'FC Tingo','Lámud')],
    'rodadas':tuple(tuple((d,*j) for j in jogos) for d,jogos in (
        ('2026-03-29',((COH,TIN,4,2),(CHO,KAR,0,0),(SJU,UNI,3,0))),
        ('2026-04-05',((TIN,PAU,1,2),(CHO,COH,1,4),(UNI,KAR,1,2))),
        ('2026-04-19',((SJU,TIN,2,2),(KAR,COH,3,3),(PAU,CHO,4,1))),
        ('2026-04-26',((UNI,COH,4,1),(KAR,PAU,2,2),(SJU,CHO,3,1))),
        ('2026-05-03',((UNI,TIN,3,0),(COH,PAU,1,8),(KAR,SJU,0,2))),
        ('2026-05-10',((CHO,TIN,3,0),(SJU,COH,4,3),(PAU,UNI,8,4))),
        ('2026-05-17',((TIN,KAR,0,3),(UNI,CHO,3,0),(PAU,SJU,4,1))),
    )),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=distrital&liga=lamud',
        'https://sqala.tv/actualidad/copa-peru-amazonas-ya-tiene-a-sus-primeros-clasificados-a-la-departamental',
        'https://fpf.org.pe/wp-content/uploads/2026/06/REGLAMENTO-COPA-PERU-2026.pdf',
    ],
    'projecoes':[
        'A distrital entrega os dois classificados aos lugares da final de Luya usados na edição de referência. '
        'A fase provincial anterior à final depende do programa local. Os dois descensos usam o art. 6 como referência.',
        'A ficha San Juan–Unión Juvenil registra 3–0, e a matéria da estreia registra 1–1. O 3–0 reproduz '
        'a tabela publicada de 13 pontos de San Juan e nove de Unión Juvenil. Os finalistas são os mesmos.',
    ],
}

HUAMBO={
    'nome':'Huambo','codigo':'PERU_DIST_HUAMBO','cid':883,'rid':63073,'pernas':2,
    'distrital':(63056,0),'salto_provincial':False,'campo':[HUA,SMI,MIR,REN],
    'novos':[(SMI,'Señor de los Milagros','Huambo'),(MIR,'Miraflores FC','Huambo'),
             (REN,'Sport Renovación','Huambo')],
    'rodadas':tuple(tuple((d,*j) for j in jogos) for d,jogos in (
        ('2026-03-22',((MIR,SMI,1,2),(REN,HUA,1,1))),
        ('2026-03-29',((MIR,HUA,0,8),(SMI,REN,4,0))),
        ('2026-04-02',((REN,MIR,1,4),(HUA,SMI,3,0))),
        ('2026-04-12',((HUA,MIR,0,1),(REN,SMI,1,0))),
        ('2026-04-19',((HUA,REN,7,1),(SMI,MIR,4,2))),
        ('2026-04-26',((MIR,REN,0,0),(SMI,HUA,0,0))),
    )),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=distrital&liga=huambo',
        'https://sqala.tv/actualidad/copa-peru-amazonas-ya-tiene-a-sus-primeros-clasificados-a-la-departamental',
    ],
    'projecoes':[
        'A rodada intermediária de 12/04 e seus dois placares são de controle. O replay preserva os 11 pontos '
        'publicados do campeão Juventud Cultural. Os dois empates de 26/04 recebem mandos nominais inversos '
        'para o escritor de turno e returno. O art. 6 fornece o parâmetro de dois descensos, '
        'sujeito à homologação local. Os cadastros não atribuem nomes sem súmula ou plantel publicado.',
    ],
}

_FICHAS_SAN_NICOLAS={
    ONC:('5b3b2296-153c-414e-a66f-38e3af8a6820',(
        'Nilson Tafur|Erick Vargas',
        'Jefferson Lopez|Johan Bardales|Deybi Carrascal|Deyman Huaman|Victor Torres',
        'Litman Mori|Sebastian Montesinos Onchic|Ricardo Saavedra|Cristian Riva|Jhonatan Alvarado Chavez|Samuel Portocarrero|Maicol Inga',
        'Fernando Grandez|Jairo Villalobos|Carlos Villalobos|Dilverth Grandez',
    )),
    MAR:('fcbca09a-929e-4da7-8ad8-db50630f20a7',(
        'Moisés Novoa|Nelson Portocarrero',
        'Iván Santillán|Milton Rodríguez|Josué Portocarrero|Javier Saavedra|Omar López|Eduar Hernández|Moisés Portocarrero',
        'Kevin Salazar|Taylor Herrera|Brayan Aguilar|Michel Gonzales|Jhoner Ortiz|Toni López|Frank Saldaña|Jeison Chacón|Harly Olivares|Carlos Hidalgo',
        'Jhoner Hernández|Jheyson Davan|Renzo Ludeña|Cristian Revilla|Carlos Ludeña',
    )),
}
SAN_NICOLAS={
    'nome':'San Nicolás','codigo':'PERU_DIST_SAN_NICOLAS','cid':876,'rid':63058,
    'distrital':(63056,1),'salto_provincial':False,'campo':[ANI,ONC,LON,MAR,AMA],
    'novos':[(ONC,'Deportivo Onchic','San Nicolás'),(LON,'R. Longar','San Nicolás'),
             (MAR,'D. Mariscal','San Nicolás'),(AMA,'D. Amazonas','San Nicolás')],
    'atletas':{tid:[{'nome':n,'posicao':p,'fonte':'https://www.sqala.tv/deportes/equipo/'+ficha}
                    for p,grupo in zip((0,1,5,12),listas,strict=True) for n in grupo.split('|')]
               for tid,(ficha,listas) in _FICHAS_SAN_NICOLAS.items()},
    'rodadas':tuple(tuple((d,*j) for j in jogos) for d,jogos in (
        ('2026-03-22',((ANI,ONC,5,1),(AMA,LON,0,1))),
        ('2026-03-29',((LON,MAR,0,0),(AMA,ONC,0,1))),
        ('2026-04-05',((ANI,LON,3,3),(MAR,AMA,3,3))),
        ('2026-04-19',((MAR,ONC,1,2),(AMA,ANI,2,4))),
        ('2026-04-26',((ONC,LON,1,0),(ANI,MAR,2,0))),
    )),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=distrital&liga=san-nicolas',
        'https://sqala.tv/actualidad/copa-peru-resultados-de-la-jornada-del-22-de-marzo',
        'https://sqala.tv/actualidad/copa-peru-amazonas-ya-tiene-a-sus-primeros-clasificados-a-la-departamental',
    ],
    'projecoes':[
        'Cinco clubes disputam turno único. A vaga de Rodríguez de Mendoza segue o líder distrital, '
        'conforme a campanha de dez pontos de Señor de Ánimas. O art. 6 define dois descensos.',
    ],
}


def serie(a,b,x,y,z,w):
    return ((a,b,x,y,0,0),(b,a,z,w,0,0))


LUYA={
    'nome':'Luya','codigo':'PERU_PROV_LUYA','cid':881,'rid':63072,
    'direto':True,'pernas':2,'mandos_fixos':True,'provincial':(63023,8,9),
    'campo':[PAU,SJU],'novos':(),
    'fases':(('2026-05-31','2026-06-14',(1,2)),),
    'decisivos':serie(SJU,PAU,1,4,1,1),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=provincial&liga=luya',
        'https://www.sqala.tv/deportes/copa-peru-2026/d9cbc31c-dc85-46b3-8067-b689f2e1891d',
        'https://www.sqala.tv/deportes/copa-peru-2026/adb09a4a-2386-4044-801c-67a8fb6b70ad',
        'https://sqala.tv/actualidad/copa-peru-2026-asi-se-jugara-la-etapa-departamental-en-amazonas',
    ],
    'projecoes':[
        'A final usa o 5–2 para Paujamarca no quadro dos dois jogos. O anúncio departamental chama '
        'San Juan de campeão. A ordem inicial preserva os mandos departamentais registrados. '
        'Em carreira, o desfecho da final ordena as mesmas duas vagas. As fases anteriores ficam como referência.',
    ],
}


UTCUBAMBA={
    'nome':'Utcubamba','codigo':'PERU_PROV_UTCUBAMBA','cid':887,'rid':63077,
    'direto':True,'pernas':2,'mandos_fixos':True,'provincial':(63023,6,4),
    'campo':[BAR,SFA,80402,80403],
    'novos':[(80402,'Unión Deportiva Trapichillo','Cumba'),(80403,'Unión Juventud de Cajaruro','Cajaruro')],
    'fases':(('2026-05-17','2026-05-24',(1,3,4,2)),('2026-05-31','2026-06-14',(32770,32769))),
    'decisivos':(
        (80402,BAR,2,2,0,0),(BAR,80402,3,1,0,0),
        (SFA,80403,1,1,0,0),(80403,SFA,1,1,2,4),
        (BAR,SFA,2,1,0,0),(SFA,BAR,1,0,2,4),
    ),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=provincial&liga=utcubamba',
        'https://www.sqala.tv/deportes/copa-peru-2026/18a2f8f0-98cf-46f4-956f-fcdb4233686a',
        'https://www.sqala.tv/deportes/copa-peru-2026/5b153d8f-633c-4cd4-a28f-df2e1081464d',
        'https://www.sqala.tv/deportes/copa-peru-2026/e9f7004b-b8a5-4a6a-82b2-2083c7874314',
        'https://www.sqala.tv/actualidad/copa-peru-2026-estos-son-los-doce-equipos-que-disputaran-la-etapa-departamental-de-amazonas',
    ],
    'projecoes':[
        'A referência abre com os quatro semifinalistas publicados. A seleção dos quatro entre as cinco séries '
        'iniciais aguarda as bases complementares e as respectivas decisões. '
        'A ida Trapichillo–Barza usa 2–2 da ficha da semifinal. A ficha avulsa registra 0–0.',
    ],
}


MENDOZA={
    'nome':'Rodríguez de Mendoza','codigo':'PERU_PROV_MENDOZA','cid':874,'rid':63056,
    'direto':True,'pernas':2,'mandos_fixos':True,'provincial':(63023,10,11),
    'campo':[HUA,ANI],'novos':(),
    'fases':(('2026-05-31','2026-06-14',(2,1)),),
    'decisivos':serie(HUA,ANI,3,2,1,3),
    'fontes':[
        'https://www.sqala.tv/deportes/copa-peru-2026?etapa=provincial&grupo=final&liga=rodriguez-de-mendoza',
        'https://www.sqala.tv/actualidad/copa-peru-2026-estos-son-los-doce-equipos-que-disputaran-la-etapa-departamental-de-amazonas',
    ],
    'projecoes':[
        'A provincial de referência reúne os dois finalistas já inscritos por suas ligas de origem. '
        'A final define a ordem no campo departamental. A temporada seguinte depende das inscrições locais.',
    ],
}


AMAZONAS={
    'nome':'Amazonas','cid':854,'rid':63023,'pernas':2,'mandos_fixos':True,
    'campo':[SAC,JPI,*range(79916,79926)],
    'novos':tuple(zip(range(79916,79926),(
        'Pedagógico César Vallejo','Sport Copallín','San Francisco de Asís','Unión Comercial',
        'AD Barza Sport','FC San Valentín','FC Paujamarca','San Juan de Luya',
        'Juventud Cultural Huambo','Señor de Ánimas',
    ),('Bagua','Copallín','Lonya Grande','Jazán','Bagua Grande','Yambrasbamba',
       'Lámud','Luya','Huambo','Carapungo'),strict=True)),
    'fontes':[
        'https://sqala.tv/actualidad/copa-peru-2026-asi-se-jugara-la-etapa-departamental-en-amazonas',
        'https://sqala.tv/actualidad/copa-peru-en-amazonas-fechas-partidos-y-sedes-de-la-segunda-fase-de-la-etapa-departamental-2',
        'https://www.sqala.tv/actualidad/equipos-clasificados-a-semifinales-en-la-copa-peru-etapa-departamental-en-amazonas',
        'https://en.wikipedia.org/wiki/2026_Ligas_Departamentales_del_Per%C3%BA#Liga_Departamental_de_Amazonas',
        'https://www.youtube.com/watch?v=vw3VtK3nk7A',
    ],
    'grupos':((PED,COP,SFA,COM,BAR,VAL),(PAU,JPI,SJU,SAC,HUA,ANI)),
    'rodadas':(
        tuple(('2026-06-21',*j) for j in (
            (PED,BAR,4,0),(SFA,COM,4,3),(VAL,COP,0,4),(PAU,HUA,2,2),(SAC,SJU,3,1),(ANI,JPI,2,3))),
        (('2026-06-27',JPI,ANI,0,0),*(('2026-06-28',*j) for j in (
            (BAR,PED,0,3),(COM,SFA,2,2),(COP,VAL,1,0),(HUA,PAU,1,2),(SJU,SAC,4,2)))),
    ),
    'fases':(
        ('2026-07-04','2026-07-11',(257,260,1,3,4,2,258,259)),
        ('2026-07-19','2026-07-25',(32769,32770,32772,32771)),
        ('2026-08-01',None,(32769,32770)),
    ),
    'decisivos':(
        *serie(SAC,PAU,2,0,0,5),*serie(SFA,PED,1,0,1,1),
        *serie(COP,COM,0,2,1,1),*serie(SJU,JPI,2,4,8,1),
        *serie(SFA,SAC,1,0,4,2),*serie(COM,JPI,1,2,2,1),(SAC,JPI,4,2,0,0),
    ),
    'projecoes':[
        'A programação anterior à estreia previa duas chaves de quatro na segunda etapa. '
        'A candidata reproduz os cruzamentos do boletim posterior, com quartas, semifinais e final única.',
        'A primeira fase usa as posições de cada grupo. O empate total San Juan–Sachapuyos '
        'usa a precedência do campo de referência, coerente com os pênaltis de 8–7 de 2026.',
        'As quartas e a volta das semifinais agrupam mandos nas primeiras datas publicadas de cada rodada. '
        'As duas datas da volta da primeira fase são preservadas por partida.',
    ],
}
