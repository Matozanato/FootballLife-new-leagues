"""Referência de Arequipa, da repescagem à liguilla final."""
from copa_peru_clubes import IDS

VIA,VIR=IDS['Viargoca FC'],IDS['Virgen de las Nieves']
COL,PNP,EST,BOY,AGR,COP,JUV,SPE,CAM,MAJ,CIM,ESP=range(79946,79958)
V=0x8000
R=0xb000


def serie(a,b,x,y,z,w):
    return ((a,b,x,y,0,0),(b,a,z,w,0,0))


AREQUIPA={
    'nome':'Arequipa','cid':858,'rid':63029,'pernas':2,'mandos_fixos':True,'direto':True,
    'campo':[VIA,VIR,*range(79946,79958)],
    'novos':tuple(zip(range(79946,79958),(
        'Deportivo Colón','Amigos de la PNP','CSD Estrella','Sport Boys Mollendo','Defensor Agrario',
        'Deportivo Copacabana','Juventus Vista Alegre','CSD Sport Perú','Deportivo Camaná',
        'Deportivo Municipal Majes','CIMAC FC','Espiga Dorada FBC',
    ),('Punta de Bombón','Arequipa','Camaná','Mollendo','Caylloma','Condesuyos','Caravelí',
       'Castilla','Camaná','Majes','Arequipa','Castilla'),strict=True)),
    'fontes':[
        'https://diariocorreo.pe/deportes/copa-peru-etapa-departamental-en-arequipa-se-inicia-el-27-de-junio-noticia/',
        'https://deporteaqp.blogspot.com/2026/07/quedan-8-equipos-en-la-etapa.html',
        'https://www.futbolperuano.com/copa-peru/noticias/arequipa-confirmo-a-su-segundo-clasificado-a-la-etapa-nacional-de-la-copa-peru-2026-598387',
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Arequipa',
    ],
    'fases':(
        ('2026-06-27','2026-07-05',(3,1,4,5,2,6,7,8,9,10,11,12,14,13)),
        ('2026-07-12','2026-07-18',(V+4,V+2,V+1,V+7,V+6,V+3,R+1,V+5)),
    ),
    'decisivos':(
        *serie(VIA,COL,3,0,1,0),*serie(EST,PNP,0,5,8,1),*serie(BOY,VIR,1,1,5,0),
        *serie(COP,AGR,4,4,5,0),*serie(SPE,JUV,0,1,1,0),*serie(MAJ,CAM,1,2,2,2),
        *serie(CIM,ESP,3,2,2,4),
        *serie(PNP,AGR,8,2,0,2),*serie(CIM,VIA,0,0,2,0),
        *serie(VIR,CAM,2,1,0,1),*serie(JUV,COL,2,1,2,0),
    ),
    'liga_final':63030,
    'rodadas_finais':(
        (1,'2026-07-26',PNP,VIA,1,1),(1,'2026-07-26',VIR,COL,1,1),
        (2,'2026-08-02',VIR,PNP,3,3),(2,'2026-08-02',COL,VIA,0,1),
        (3,'2026-08-09',PNP,COL,3,1),(3,'2026-08-09',VIA,VIR,4,0),
        (4,'2026-08-16',COL,VIR,1,1),(4,'2026-08-16',VIA,PNP,1,0),
        (5,'2026-08-23',PNP,VIR,2,3),(5,'2026-08-23',VIA,COL,3,0),
        (6,'2026-08-30',VIR,VIA,3,2),(6,'2026-08-30',COL,PNP,0,3),
    ),
    'projecoes':[
        'A repescagem usa pontos, saldo e gols, reproduzindo a vaga de Deportivo Colón. '
        'O último critério em empate total segue a ordem das séries.',
        'Os dois W.O. de Deportivo Colón são placares de controle no replay. Em nova abertura '
        'as partidas são geradas com os classificados da carreira.',
        'As rodadas eliminatórias com partidas em duas datas usam o primeiro dia como data nominal.',
    ],
}
