"""Referência das séries e da repescagem departamental de Ica."""
from copa_peru_clubes import IDS

DIA,BAD=IDS['Domingo Dianderas FC'],IDS['Bad Boys']
MUN,CCO,DAT,CRI,LOL,REA,LIR,SFE,HUA,NAC=range(79926,79936)
V=0x8000
R=0xb000


def serie(a,b,x,y,z,w,p=0,q=0):
    return ((a,b,x,y,0,0),(b,a,z,w,p,q))


ICA={
    'nome':'Ica','cid':855,'rid':63024,'pernas':2,'mandos_fixos':True,
    'campo':[DIA,BAD,*range(79926,79936)],
    'novos':tuple(zip(range(79926,79936),(
        'Defensor Municipal FBC','Juventud Ccontacc','DAT Agropecuarios','Cristal de Parcona',
        'Lolo Fernández','Juventud Real Miraflores','Juventud Lircay','Juventud Santa Fe',
        'Academia Huampullo','Atlético Nacional de La Tinguiña',
    ),('Marcona','Lucanas','Palpa','Parcona','Lucanas','Palpa','Pisco','Nasca','Chincha','La Tinguiña'),strict=True)),
    'fontes':[
        'https://diariocorreo.pe/edicion/ica/hoy-inicia-la-etapa-departamental-ica-de-la-copa-peru-2026-noticia/',
        'https://diariocorreo.pe/edicion/ica/copa-peru-2026-ocho-clasificados-a-los-cuartos-de-final-de-la-etapa-departamental-ica-noticia/',
        'https://elcomercio-diariocorreo-prod.cdn.arcpublishing.com/edicion/ica/pisco-bad-boys-clasifica-a-semifinales-tras-una-epica-definicion-por-penales-noticia/',
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Ica',
    ],
    'direto':True,
    'fases':(
        ('2026-07-12','2026-07-18',(1,3,5,4,7,6,2,8,10,9,12,11)),
        ('2026-07-25','2026-08-02',(V+6,R+2,V+1,V+3,V+5,V+4,V+2,R+1)),
        ('2026-08-09','2026-08-15',(V+3,V+2,V+4,V+1)),
        ('2026-08-23',None,(V+2,V+1)),
    ),
    'decisivos':(
        *serie(MUN,DIA,1,1,1,1,3,4),*serie(CCO,DAT,1,1,2,1),*serie(CRI,LOL,2,2,2,0),
        *serie(REA,BAD,0,2,0,0),*serie(LIR,SFE,0,1,2,1),*serie(HUA,NAC,1,1,1,0),
        *serie(CCO,NAC,0,1,0,0),*serie(LOL,MUN,2,1,1,1),
        *serie(BAD,SFE,1,0,2,1,4,5),*serie(DIA,DAT,3,0,1,0),
        *serie(LOL,BAD,0,4,0,2),*serie(NAC,DIA,0,0,2,1),(DIA,BAD,2,0,0,0),
    ),
    'projecoes':[
        'Ica ordena os seis segundos por pontos, saldo e gols. Empates totais usam a ordem da primeira fase '
        'como provisão enquanto falta o último critério da liga.',
        'A rodada reúne os mandos na primeira data publicada. O replay usa a decisão homologada de '
        'Santa Fe–Bad Boys após a interrupção da volta das quartas.',
    ],
}
