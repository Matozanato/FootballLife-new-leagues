"""La Libertad, quatro grupos em ida e volta, semifinais e final única."""
from datetime import date,timedelta
from copa_peru_clubes import IDS

RIVER,INCA=IDS['FC Sport River'],IDS['Deportivo El Inca']
BEL,ADE,PAL,OLA,MAR,PAM,PRE,LLA,MAC,OVA,HUA,AMA,ARR,TIZ=range(79886,79900)
GRUPOS=((BEL,ADE,PAL,OLA),(RIVER,MAR,PAM,PRE),(INCA,LLA,MAC,OVA),(HUA,AMA,ARR,TIZ))
RESULTADOS=(
    ((HUA,ARR,6,1),(PAL,ADE,0,2),(BEL,OLA,14,0),(PAM,MAR,2,6),(RIVER,PRE,6,0),(LLA,OVA,4,0),(MAC,INCA,1,2),(AMA,TIZ,1,1)),
    ((ARR,AMA,3,9),(ADE,BEL,0,2),(OLA,PAL,4,2),(MAR,RIVER,0,0),(PRE,PAM,1,2),(OVA,MAC,2,5),(INCA,LLA,0,0),(TIZ,HUA,1,4)),
    ((PAL,BEL,1,3),(ADE,OLA,10,2),(PAM,RIVER,0,11),(MAR,PRE,2,0),(LLA,MAC,3,3),(OVA,INCA,2,4),(AMA,HUA,4,0),(TIZ,ARR,1,3)),
    ((INCA,MAC,2,0),(ARR,HUA,0,2),(OLA,BEL,0,3),(ADE,PAL,3,2),(MAR,PAM,7,0),(PRE,RIVER,0,4),(OVA,LLA,1,4),(TIZ,AMA,1,7)),
    ((LLA,INCA,1,0),(BEL,ADE,3,1),(HUA,TIZ,3,0),(PAL,OLA,3,0),(RIVER,MAR,2,1),(PAM,PRE,2,2),(MAC,OVA,3,0),(AMA,ARR,3,0)),
    ((BEL,PAL,7,0),(HUA,AMA,3,2),(ARR,TIZ,0,0),(RIVER,PAM,14,0),(PRE,MAR,2,3),(MAC,LLA,1,1),(INCA,OVA,7,2),(OLA,ADE,0,0)),
)

LIBERTAD={
    'nome':'La Libertad','cid':852,'rid':63021,
    'campo':[RIVER,INCA,*range(79886,79900)],'grupos':GRUPOS,'pernas':2,
    'novos':tuple(zip(range(79886,79900),(
        'Juventud Bellavista','ADEJ','Palmeiras FC','José Olaya','Atlético Mariscal Sucre',
        'Pampas de San Isidro','FC La Premier','Unión Juventud Llacuabamba','Defensor Macabí',
        'Defensor El Óvalo','Sporting Huamachuco','Amaro Alza Arbulu','Arriba Perú','Unión Tizal',
    ),('La Esperanza','Jequetepeque','Pacasmayo','Tayabamba','Chepén','Cascas','Cascas',
       'Llacuabamba','Paiján','Chepén','Huamachuco','Rázuri','Sánchez Carrión','Virú'),strict=True)),
    'fontes':[
        'https://www.futboltrujillano.com/copa-peru-asi-se-jugara-la-etapa-departamental-en-la-libertad-equipos-y-fecha-de-inicio-fixture-grupos-ultimas-noticias-sorteo/',
        'https://www.futbolperuano.com/copa-peru/noticias/fixture-de-la-liga-departamental-de-la-libertad-en-la-copa-peru-2026-588236',
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_La_Libertad',
        'https://www.futboltrujillano.com/copa-peru-2026-sport-river-es-el-campeon-de-la-departamental/',
    ],
    'rodadas':tuple(tuple(((date(2026,6,28)+timedelta(days=7*i)).isoformat(),*j) for j in r)
                    for i,r in enumerate(RESULTADOS)),
    'fases':(('2026-08-09','2026-08-16',(1,257,513,769)),('2026-08-23',None,(32769,32770))),
    'decisivos':((BEL,RIVER,1,3,0,0),(RIVER,BEL,1,0,0,0),
                 (INCA,HUA,2,0,0,0),(HUA,INCA,1,1,0,0),
                 (RIVER,INCA,1,1,4,2)),
    'sem_placar':((ARR,TIZ),(OLA,ADE)),
}
