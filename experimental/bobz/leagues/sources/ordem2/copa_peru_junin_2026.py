"""Junín: três cortes por grupos e quadrangular nacional de referência."""
from collections import defaultdict
import json
from pathlib import Path

from abertura import check
from copa_peru_clubes import IDS


def edicao():
    fonte=Path(__file__).with_name('copa_peru_inventario_2026.json')
    ref=json.loads(fonte.read_bytes())['departamentos']['Junín']
    ces,cha='C.E.S.A','Atlético Chanchamayo'
    ids={ces:IDS['C.E. San Agustín'],cha:IDS[cha]}
    novos=[]
    for p in ref['participantes']:
        cidade=p['origem'].rsplit(' ',2)[0]
        for n in p['clubes']:
            if n not in ids:
                i=ids[n]=80138+len(novos)
                nome={'C.D. Municipal':'Deportivo Municipal de La Oroya','A.D. Racing':'Racing Satipo',
                      'Asociación Deporivo Cóndor':'Asociación Deportivo Cóndor'}.get(n,n)
                novos.append((i,nome,cidade))
    aliases={'C.E.S.A.':ces,'Defensor Concepción':'Defensor Concepción F.C.',
             'Municipal Usibamba':'Club Municipal Usibamba','Unión Perené':'Unión Perene',
             'Asociación Deportivo Cóndor':'Asociación Deporivo Cóndor'}
    etapas=[]
    for rid,f in enumerate(ref['fases'],63049):
        rodadas=[]
        for t in f['tabelas']:
            if t['tipo']!='jogos': continue
            jogos=[]
            for j in t['confrontos']:
                a,b=(ids[aliases.get(j[k],j[k])] for k in ('local','visitante'))
                partes=j['dia'].split()
                data=(f'2026-{("junio","julio","agosto").index(partes[-1])+6:02d}-{int(partes[0]):02d}'
                      if partes[0].isdigit() else '2026-08-30')
                placar=j['placar'] if j['placar'] is not None else (0,0)
                jogos.append((data,a,b,*placar))
            rodadas.append(tuple(sorted(jogos,key=lambda j:j[0])))
        campo=list(dict.fromkeys(k for rod in rodadas for _,a,b,_,_ in rod for k in (a,b)))
        grupos=[];usados=set()
        adversarios=defaultdict(set);tabelas=defaultdict(lambda:[0,0,0,0])
        for rodada in rodadas:
            for _,a,b,x,y in rodada:
                adversarios[a].add(b);adversarios[b].add(a)
                for k,g,s in ((a,x,y),(b,y,x)):
                    linha=tabelas[k]
                    linha[0]+=3 if g>s else int(g==s)
                    linha[1]+=int(g>s);linha[2]+=g-s;linha[3]+=g
        for k in campo:
            if k in usados: continue
            grupo=tuple(i for i in campo if i==k or i in adversarios[k])
            check(len(grupo)==4 and not usados.intersection(grupo),'Grupo de Junín incompleto')
            grupos.append(grupo);usados.update(grupo)
        etapa={'rid':rid,'campo':campo,'grupos':grupos,'rodadas':rodadas}
        if etapas:
            ant=etapas[-1];ref_slots=ant.pop('classificados')
            check(set(campo)==ref_slots.keys(),'Corte de Junín difere dos classificados publicados')
            etapa['refs']=[ref_slots[k] for k in campo]
        if rid<63052:
            ordenados=[sorted(g,key=tabelas.get,reverse=True) for g in grupos]
            corte=3 if rid==63049 else 2
            classificados={k:(gi<<8)+p for gi,g in enumerate(ordenados) for p,k in enumerate(g[:corte],1)}
            if corte==3:
                quarto=max((g[3] for g in ordenados),key=tabelas.get)
                classificados[quarto]=0xe201
            etapa['classificados']=classificados
        etapas.append(etapa)
    check([len(t['campo']) for t in etapas]==[20,16,8,4],'Formato de Junín divergente')
    return {
        'nome':'Junín','codigo':'PERU_DEP_JUNIN','cid':871,'rid':63049,'pernas':1,
        'campo':[ids[ces],ids[cha],*(k for k in ids.values() if k not in (ids[ces],ids[cha]))],
        'novos':novos,'etapas_grupos':etapas,'fontes':[
            ref['indice'],
            'https://diarioprimicia.com/copa-peru-departamental-en-segunda-fase-con-16-equipos/',
            'https://elcomercio-diariocorreo-prod.cdn.arcpublishing.com/edicion/huancayo/los-clasificados-a-la-tercera-fase-de-copa-peru-junin-ya-tiene-a-los-ocho-grandes-noticia/',
            'https://www.futbolperuano.com/copa-peru/noticias/los-cuatro-clasificados-al-cuadrangular-final-de-junin-de-la-copa-peru-2026-596438',
        ],
        'projecoes':[
            'A abertura segue 20, 16, oito e quatro clubes. O anúncio de hexagonal foi superado '
            'pelo programa posterior de dois grupos de quatro e quadrangular final.',
            'A bancada usa 0–0 para Canarios–Racing e Defensor Concepción–Sumar Motors. '
            'Esses controles completam os mandos simulados e não alteram as vagas da referência.',
        ],
    }
