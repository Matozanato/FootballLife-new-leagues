"""Campo e mandos da Departamental de Lambayeque que alimenta a Copa Perú."""
from collections import defaultdict
import json
from pathlib import Path

from abertura import check
from copa_peru_inventario_local import CRUZAMENTOS

CID,RID=882,63063
ALIASES={
    'Bolognesi':'C.C.D. Bolognesi','San Martín':'C.D.U.J. San Martín',
    'Santa Rosa':'C.D. Santa Rosa','C.D.Santa Rosa':'C.D. Santa Rosa',
    'San Miguel':'C.D. San Miguel','Sport Tifón':'C.S.D. Sport Tifón',
    'Defensor Grau':'C.D. Defensor Grau','Sport Victoria':'C.D. Sport Victoria',
    'Dos de Mayo':'C.D. Dos de Mayo','San Juan Bautista':'F.C. San Juan Bautista',
    'Cruz de Chalpón':'C.C.D. Cruz de Chalpón','Sport Mulato':'Club Sport Mulato',
    'Vasco de Gama':'C.S.C.D. Vasco de Gama','Zelada Jr.':'Zelada Jr. F.C.',
}


def data(texto):
    d,_,m=texto.split()
    meses={'junio':6,'julio':7,'agosto':8}
    return f'2026-{meses[m]:02d}-{int(d):02d}'


def edicao(elencos=None):
    inventario=Path(__file__).with_name('copa_peru_inventario_2026.json')
    base=json.loads(inventario.read_bytes())['departamentos']['Lambayeque']
    historico=base['apuracao_referencia']
    clubes=(elencos or {}).get('clubes',{})
    nomes=[row[0] for row in historico['tabela']]
    novos=[n for n in nomes if n not in ('C.C.D. Cachorro','C.C.D. Cruz de Chalpón')]
    ids={**dict(zip(novos,range(80300,80318),strict=True)),
         'C.C.D. Cachorro':79117,'C.C.D. Cruz de Chalpón':79115}

    adj=defaultdict(set)
    rodadas=[]
    tabelas=[[t['confrontos'] for t in f['tabelas'] if t['tipo']=='jogos'] for f in base['fases']]
    for jogos in tabelas[0]:
        rodada=[]
        for j in jogos:
            a,b=(ids[ALIASES.get(j[k],j[k])] for k in ('local','visitante'))
            adj[a].add(b)
            adj[b].add(a)
            rodada.append((data(j['dia']),a,b,*j['placar']))
        rodadas.append(tuple(rodada))
    grupos=tuple(dict.fromkeys(tuple(sorted({k,*v})) for k,v in adj.items()))
    check(len(grupos)==5 and all(len(g)==4 for g in grupos),'Grupos de Lambayeque incompletos')

    fases,decisivos,reservas=[],[],[]
    refs={nome:0x1000+i for i,nome in enumerate(nomes,1)}
    for i,series in enumerate(historico['series']):
        idas,voltas=tabelas[1][2*i:2*i+2]
        fases.append((min(data(r['dia']) for r in idas),min(data(r['dia']) for r in voltas),
                      tuple(refs[t] for s in series for t in reversed(s['clubes_ida']))))
        novos_refs={}
        for ordem,s in enumerate(series,1):
            a,b=s['clubes_ida']
            ida=next(j for j in idas if (j['local'],j['visitante'])==(a,b))
            volta=next(j for j in voltas if (j['local'],j['visitante'])==(b,a))
            reservas.extend(((fases[-1][0],data(ida['dia']),ids[a],ids[b]),
                             (fases[-1][1],data(volta['dia']),ids[b],ids[a])))
            decisivos.extend(((ids[a],ids[b],*s['gols_ida'],0,0),
                               (ids[b],ids[a],*s['gols_volta'],*(s['penaltis_volta'] or (0,0)))))
            novos_refs[s['vence']]=0x8000+ordem
        refs=novos_refs
    final=historico['final']
    a,b=final['local'],final['visitante']
    fases.append((data(final['dia']),None,(refs[a],refs[b])))
    decisivos.append((ids[a],ids[b],*final['placar'],0,0))
    return {
        'nome':'Lambayeque','cid':CID,'rid':RID,'pernas':1,'mandos_fixos':True,
        'campo':[79117,79115,*[ids[n] for n in novos]],'grupos':grupos,'rodadas':tuple(rodadas),
        'fases':tuple(fases),'decisivos':tuple(decisivos),
        'datas_chave':reservas,
        'novos':[(ids[n],n,clubes.get(n,{}).get('cidade') or 'Lambayeque') for n in novos],
        'atletas':{ids[n]:dados['atletas'] for n,dados in clubes.items() if n in novos},
        'fontes':[base['indice'],*CRUZAMENTOS['Lambayeque'].values()],
        'projecoes':['As três eliminatórias decidem primeiro pelos pontos e usam pênaltis no empate.',
                    'A primeira data publicada da fase é nominal. Os mandos de referência mantêm as datas específicas.'],
    }
