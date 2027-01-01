"""Grades e apuração da Primera Divisional C, AUF 2026."""
import json
from pathlib import Path

from divisional_d import ordinal

DIR=Path(__file__).resolve().parent
C=json.loads((DIR/'primera_c_2026.json').read_text('utf8'))
CID, INICIAL, CHAVE, FINAL, ACESSO=818,17408,18432,21504,22528
COOPER, BELLA_VISTA, URUGUAY_MONTEVIDEO=77817,77815,73601


def ordenar(jogos):
    tabela={}
    for j in jogos:
        a,b=j['mandante'],j['visitante']
        ga,gb=j['placar']
        vencedor=j['pontos_administrativos_para']
        for t,f,c in ((a,ga,gb),(b,gb,ga)):
            linha=tabela.setdefault(t,[0,0,0])
            pontos=(3*int(t==vencedor)) if vencedor else (3 if f>c else int(f==c))
            linha[0]+=pontos
            linha[1]+=f-c
            linha[2]+=f
    return sorted(tabela,key=tabela.get,reverse=True),tabela


def reconstituir():
    grupos=[ordenar([j for j in C['jogos'] if j['serie']==s])[0] for s in 'ABC']
    por_merito={t for g in grupos for t in g[:6]}
    substituicoes={77833:77827,77829:77822,77826:77834}
    fase=[j for j in C['jogos'] if j['fase']=='final']
    ordem, tabela=ordenar(fase)
    if {substituicoes.get(t,t) for t in por_merito}!=set(ordem) or len(fase)!=153:
        raise ValueError('Suplência da edição da AUF divergente')
    if ordem[:2]!=[77815,77836] or [tabela[t][0] for t in ordem[:3]]!=[40,35,34]:
        raise ValueError('Classificação final da C divergente')
    semis=[(j['mandante'],j['visitante']) for j in C['jogos'] if j['fase']=='semi']
    if set(semis)!={(77818,77825),(77821,77832)}:
        raise ValueError('Semifinais do Inicial divergentes')
    final,=[j for j in C['jogos'] if j['fase']=='final_inicial']
    if (final['mandante'],final['visitante'],final['placar'])!=(77821,77818,[3,1]):
        raise ValueError('Final do Inicial divergente')
    return {'series_por_ordem':grupos,'substituicoes_2026':substituicoes,
            'final_por_ordem':ordem,'primeiro_acesso':ordem[0],
            'decisao_segundo_acesso':[77821,ordem[1]],'data_decisao':'2026-12-06'}


def abrir(t):
    return URUGUAY_MONTEVIDEO if t==BELLA_VISTA else t


def grade(fase,rid):
    jogos=[j for j in C['jogos'] if j['fase']==fase and COOPER not in (j['mandante'],j['visitante'])]
    campo={abrir(t) for j in jogos for t in (j['mandante'],j['visitante'])}
    rodadas=max(j['rodada'] for j in jogos)
    g=[rid,0x100|len(campo),rodadas,len(jogos)]
    datas,ajustes,provisorias=[rid,rodadas],[],[]
    pares=set()
    for r in range(1,rodadas+1):
        duelos=[j for j in jogos if j['rodada']==r]
        usados=set()
        oficiais=[ordinal(j['data']) for j in duelos if j['data']]
        base=min(oficiais) if oficiais else datas[-1]+7
        if r>1 and base<=datas[-1]:
            base=datas[-1]+7
        datas.append(base)
        for j in duelos:
            a,b=abrir(j['mandante']),abrir(j['visitante'])
            par=frozenset((a,b))
            if len(par)!=2 or par in pares or usados & par:
                raise ValueError(f'Duelo duplicado no RID {rid}, rodada {r}')
            usados.update(par)
            pares.add(par)
            g.extend((r,a,b))
            if j['data']:
                d=ordinal(j['data'])
                if d!=base: ajustes.extend((rid,a,b,base,d))
            else:
                provisorias.append((r,a,b,base))
    return g,datas,ajustes,provisorias


def configuracao():
    resultado=reconstituir()
    g1,d1,a1,p1=grade('inicial',INICIAL)
    g2,d2,a2,p2=grade('final',FINAL)
    series=[[abrir(t) for t in g if t!=COOPER] for g in C['series'].values()]
    k1=[INICIAL,CHAVE,2026,2,d1[2],g1[3],3,2]
    for g in series:
        k1.extend((len(g),*g))
    # Líderes contra melhor segundo; a outra semifinal reúne os líderes restantes.
    k1.extend((ordinal('2026-07-04'),0,2|0x1000,0x5001,0x6001,0x5002,0x5003,
               ordinal('2026-07-11'),0,1|0x1000,0x8001,0x8002))
    inicio=d2[2]
    finalistas=[abrir(t) for t in resultado['final_por_ordem']]
    k2=[FINAL,ACESSO,2026,2,inicio,153,1,1,18,*finalistas,
        ordinal('2026-12-06'),0,1|0x1000,0x1001,0x1002]
    pool=[INICIAL,FINAL,inicio,17,2026,*(grupo*256+i for grupo in range(3) for i in range(1,7))]
    return series,(g1,g2),(d1,d2),(a1,a2),(k1,k2),pool,(p1+p2)


def receita(original):
    series,gs,ds,adjs,ks,pool,_=configuracao()
    linhas=original.decode('utf8').splitlines()
    def nums(v):return ' '.join(map(str,v))
    if any(l.startswith('league 17408 ') for l in linhas):raise ValueError('Primera C já instalada')
    for prefixo,valores in [('xline fl26_swiss_br_dates ',ds),('xline fl26_swiss_br_fixture_days ',adjs)]:
        i,=[i for i,l in enumerate(linhas) if l.startswith(prefixo)]
        linhas[i]+=' '+nums(v for grupo in valores for v in grupo)
    for rid,cup,nt,notacao,g,d,k in zip((INICIAL,FINAL),(CHAVE,ACESSO),(sum(map(len,series)),18),
            ('Primera Divisional C','Torneo Final Divisional C'),gs,ds,ks,strict=True):
        linhas.extend([f'league {rid} cid={CID} region=97 country=152 conf=4 slot=207 tier=3 '
                       f'promote=0 demote=0 clubs={nt} legs=1 cal=1 kickoff={d[2]} name={notacao}',
                       'xline fl26_swiss_brgrid '+nums(g),'xline fl26_swiss_brregional '+nums(k),
                       f'lphase {rid} {cup} 2'])
    linhas.extend(['xline fl26_swiss_brstate_pool '+nums(pool),f'lpname {CHAVE} Finales del Torneo Inicial',
                   f'lpname {ACESSO} Segundo ascenso',f'lpname {FINAL} Torneo Final'])
    nl='\r\n' if b'\r\n' in original else '\n'
    return (nl.join(linhas)+nl).encode('utf8')
