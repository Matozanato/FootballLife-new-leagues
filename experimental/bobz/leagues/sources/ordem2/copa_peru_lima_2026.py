"""Lima: tabela das duas datas iniciais e quatro rodadas eliminatórias."""
from collections import defaultdict

from abertura import check
from copa_peru_clubes import IDS

BEL,ARS=IDS['Bella Esperanza'],IDS['Arsenal - Lawn Tennis']
REG,MUN=79737,79738
(QUE,HUR,BAR,REL,STA,PEN,PIE,CUP,SRO,CAR,SMA,AIP,
 ORM,HUM,PUE,BOS,MOL,AME,POT,NAT)=range(80118,80138)
CAMPO=[BEL,ARS,REG,MUN,*range(80118,80138)]

PRIMEIRA=(
    (QUE,HUR,1,0,1,2),(BAR,REL,2,1,0,1),(MUN,STA,2,1,0,0),(PEN,PIE,0,1,3,1),
    (CUP,SRO,0,0,0,1),(CAR,BEL,0,2,9,0),(SMA,AIP,0,1,3,0),(ORM,HUM,1,3,0,1),
    (PUE,BOS,0,1,0,1),(MOL,REG,2,0,3,2),(AME,POT,0,1,0,0),(ARS,NAT,3,1,1,0),
)
IDA=tuple(('2026-07-04' if i<2 else '2026-07-05',a,b,x,y)
          for i,(a,b,x,y,_,_) in enumerate(PRIMEIRA))
VOLTA=tuple(('2026-07-11' if i in (0,5,6) else '2026-07-12',b,a,z,w)
            for i,(a,b,_,_,z,w) in enumerate(PRIMEIRA))


def serie(a,b,x,y,z,w,p=0,q=0):
    return ((a,b,x,y,0,0),(b,a,z,w,p,q))


OITAVAS=(
    serie(REG,PIE,2,2,0,1),serie(BOS,BAR,0,0,0,3),
    serie(MOL,CUP,0,1,1,0),serie(ARS,POT,2,0,2,0,8,9),
    serie(ORM,BEL,0,1,2,1),serie(NAT,AIP,4,2,1,1),
    serie(PUE,QUE,1,0,0,3),serie(HUM,MUN,2,2,2,2,1,4),
)
QUARTAS=(
    serie(BOS,PUE,1,1,2,1),serie(CUP,BEL,0,1,2,0),
    serie(HUM,REG,1,1,1,0),serie(ARS,NAT,2,2,0,2),
)
SEMIS=(serie(REG,BEL,0,0,2,1),serie(PUE,ARS,0,0,3,1))


def refs_oitavas():
    linhas=defaultdict(lambda:[0,0,0,0])
    for _,a,b,x,y in (*IDA,*VOLTA):
        for t,g,s in ((a,x,y),(b,y,x)):
            fa=linhas[t]
            fa[0]+=3 if g>s else int(g==s)
            fa[1]+=int(g>s)
            fa[2]+=g-s
            fa[3]+=g
    ordem=sorted(CAMPO,key=linhas.get,reverse=True)
    check(set(ordem[:16])=={k for jogos in OITAVAS for k in jogos[0][:2]},'Corte de Lima divergente')
    return tuple(0x1001+ordem.index(k) for jogos in OITAVAS for k in jogos[0][1::-1])


V=0x8000
LIMA={
    'nome':'Lima','cid':870,'rid':63048,'pernas':2,'mandos_fixos':True,
    'campo':CAMPO,'grupos':(CAMPO,),'rodadas':(IDA,tuple(sorted(VOLTA))),
    'novos':list(zip(range(80118,80138),(
        'Alianza Quepepampa','Sport Huracán','Barcelona Caqui','Sport Relámpago',
        'Defensor Santa Teresa','Peñarol San Mateo','Nicolás de Piérola','FC Cupiche',
        'Sport Santa Rosa','Defensor Carhua','Alianza San Mateo','AIPSA FC','Walter Ormeño',
        'Sport Humaya','Juventud Puente Bolívar','San Juan Bosco','Juventud Molino',
        'América Santa Isabel','Deportivo Potao','Juventud Naturales',
    ),(
        'Huaral','Canta','Huaral','Canta','Cañete','San Mateo','Huaura','Huarochirí','Huaral',
        'Canta','San Mateo','Barranca','Cañete','Huaura','Barranca','Huarochirí',
        'Huaura','Lima','Barranca','Huaral',
    ),strict=True)),
    'fases':(
        ('2026-07-18','2026-07-25',refs_oitavas()),
        ('2026-08-02','2026-08-08',(V+7,V+2,V+5,V+3,V+1,V+8,V+6,V+4)),
        ('2026-08-15','2026-08-23',(V+2,V+3,V+4,V+1)),
        ('2026-08-30',None,(V+1,V+2)),
    ),
    'decisivos':(*(j for s in (*OITAVAS,*QUARTAS,*SEMIS) for j in s),(BEL,ARS,1,0,0,0)),
    'fontes':[
        'https://canetedeportes.com/resultados-de-los-partidos-de-vuelta-de-la-fase-1-y-los-clasificados-a-la-siguiente-fase-2-de-la-liga-departamental-de-lima-copa-peru-2026/',
        'https://etc.pe/se-aplico-el-reglamento-la-polemica-que-deja-la-etapa-departamental-de-lima/',
        'https://www.futbolperuano.com/copa-peru/noticias/dos-equipos-de-la-liga-departamental-de-lima-son-eliminados-en-copa-peru-2026-592760',
        'https://etc.pe/copa-peru-2026-en-vivo-resultados-de-los-partidos-de-vuelta-de-la-etapa-departamental-de-lima/',
        'https://www.futbolperuano.com/copa-peru/noticias/bella-esperanza-vs-arsenal-lawn-tennis-en-vivo-por-la-final-de-la-liga-departamental-de-lima--copa-peru-598162',
    ],
    'projecoes':[
        'A primeira fase usa a classificação única de 16 aplicada em julho. '
        'Puente Bolívar e San Juan Bosco entram na disputa, como no quadro publicado. '
        'As bases previam desempate por pênaltis nessa série; a abertura segue a aplicação observada.',
        'Barcelona Caqui e Alianza Quepepampa foram excluídos. O replay usa duas derrotas por 3–0 '
        'de controle para avançar Bosco e Puente Bolívar. A carreira disputa as voltas normalmente.',
        'A volta de Arsenal–Potao aparece como 2–0 no quadro agregado e 2–2 em outro relato, '
        'ambos com 9–8 nos pênaltis. O replay usa 2–0 para Potao para reproduzir a disputa.',
    ],
}
