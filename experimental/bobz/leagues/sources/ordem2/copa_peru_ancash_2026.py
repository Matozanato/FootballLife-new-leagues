"""Áncash em 2026: 32 inscrições, três eliminatórias e quadrangular."""
import json
from pathlib import Path

from abertura import check
from copa_peru_clubes import IDS


def edicao():
    fonte=Path(__file__).with_name('copa_peru_inventario_2026.json')
    ref=json.loads(fonte.read_bytes())['departamentos']['Áncash']
    nomes={nome:prov['origem'].rsplit(' ',2)[0] for prov in ref['participantes'] for nome in prov['clubes']}
    aliases={'Sport Ayash Huamanin':'C.S. Ayash Huamanin'}
    ids={'Alianza Arenal':IDS['Alianza Arenal'],'Sport Áncash F.C.':IDS['Sport Áncash FC']}
    novos=[]
    for nome,cidade in nomes.items():
        if nome not in ids:
            tid=79970+len(novos)
            ids[nome]=tid
            novos.append((tid,nome,cidade))
    check(len(ids)==32 and len(novos)==30,'Inscrições de Áncash divergentes')

    def placares(tabela):
        for partida in tabela['confrontos']:
            a,b=(ids[aliases.get(partida[k],partida[k])] for k in ('local','visitante'))
            d,_,mes=partida['dia'].split()
            data=f'2026-{("junio","julio","agosto").index(mes)+6:02d}-{int(d):02d}'
            yield (data,a,b,*partida['placar'])

    finais=tuple((i,*j) for i,t in enumerate(ref['fases'][-1]['tabelas'][1:],1) for j in placares(t))
    slots_finais=list(dict.fromkeys(x for _,_,a,b,_,_ in finais for x in (a,b)))
    tabelas=[t for f in ref['fases'][:-1] for t in f['tabelas'] if t['tipo']=='jogos']
    campo=list(ids.values());vagas=campo[:2]
    fases=[];decisivos=[]
    anteriores=campo
    for i in range(0,len(tabelas),2):
        ida,volta=map(tuple,map(placares,tabelas[i:i+2]))
        retornos={(a,b):(d,b,a,z,w) for d,b,a,z,w in volta}
        series=[]
        for d,a,b,x,y in ida:
            e,_,_,z,w=retornos[a,b]
            saldo=x+w-y-z
            check(saldo!=0,'Falta prova de desempate em Áncash')
            series.append((a if saldo>0 else b,(d,a,b,x,y),(e,b,a,z,w)))
        if len(ida)==4:
            series.sort(key=lambda s:slots_finais.index(s[0]))
        refs=[]
        for _,(_,a,b,_,_),(_,_,_,_,_) in series:
            base=0x8000 if i else 0
            refs.extend((base+anteriores.index(b)+1,base+anteriores.index(a)+1))
        for _,p,q in series:
            decisivos.extend((*j[1:],0,0) for j in (p,q))
        fases.append((min(j[0] for j in ida),min(j[0] for j in volta),tuple(refs)))
        anteriores=[s[0] for s in series]
    check([len(f[2])//2 for f in fases]==[16,8,4] and len(finais)==12 and
          anteriores==slots_finais,'Formato de referência de Áncash divergente')
    return {
        'nome':'Áncash','codigo':'PERU_DEP_ANCASH','cid':860,'rid':63033,'pernas':2,
        'mandos_fixos':True,'direto':True,'campo':campo,'novos':novos,
        'fases':fases,'decisivos':decisivos,'liga_final':63034,'rodadas_finais':finais,
        'fontes':[
            ref['indice'],
            *ref['referencias_locais'],
            *ref['cruzamentos'].values(),
            'https://www.futbolperuano.com/copa-peru/noticias/sport-ancash-clasifico-liga-departamental-ancash-pese-a-derrota-en-copa-peru-2026-589980',
            'https://www.futbolperuano.com/copa-peru/noticias/los-cruces-de-los-cuartos-de-final-de-la-liga-departamental-de-ancash-en-copa-peru-2026-591736',
            'https://www.futbolperuano.com/copa-peru/noticias/copa-peru-el-equipo-de-jose-soto-a-un-paso-de-la-etapa-nacional-597743',
            'https://www.segundaperu.org/2026/08/ayash-huamanin-se-retira-de-la.html?m=0',
        ],
        'projecoes':[
            'Áncash usa o quadrangular efetivamente disputado. As datas das eliminatórias usam o primeiro dia de cada rodada.',
            'O replay toma os placares homologados de Ayash Huamanín como referência; a carreira mantém os jogos, sem impor a retirada de 2026.',
        ],
    }
