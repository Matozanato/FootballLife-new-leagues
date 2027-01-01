"""Temporada de referência da Copa Chile, artigos 78–81 das bases da ANFP."""
from collections import Counter
from itertools import product
import json
from pathlib import Path

from abertura import check
from chile_segunda import tabela

EDICAO=json.loads(Path(__file__).with_name('copa_chile_2026.json').read_bytes())
# Numeração C1 a C8 das bases, primeiro o visitante da volta.
OITAVAS=('C2 A1','D2 B1','A2 C1','B2 D1','G2 E1','H2 F1','E2 G1','F2 H1')


def serie(fase,a,b):
    jogos=sorted(j for j in EDICAO['eliminatorias'][fase] if set(j[1:3])=={a,b})
    check(len(jogos)==2 and jogos[0][1:3]==jogos[1][1:3][::-1],'Mando ou volta ausente')
    return jogos


def vencedor(serie):
    ida,volta=serie
    casa=ida[3]+volta[4]
    fora=ida[4]+volta[3]
    if casa==fora:
        casa,fora=EDICAO['penaltis'][f'{volta[0]}:{volta[1]}:{volta[2]}'][::-1]
    check(casa!=fora,'Campeão indefinido')
    return ida[1] if casa>fora else ida[2]


def apurar():
    d=EDICAO
    times=[c for g in d['grupos'].values() for c in g]
    check(len(set(times))==32 and set(map(str,times))==d['clubes'].keys(),'Os 32 participantes divergem')
    sementes={}
    for letra,inscritos in d['grupos'].items():
        jogos=d['jogos'][letra]
        check(Counter((a,b) for _,_,a,b,*_ in jogos)==Counter((a,b) for a,b in product(inscritos,repeat=2) if a!=b),
              'Confrontos de ida e volta incompletos')
        for r in range(1,7):
            check(Counter(t for j in jogos if j[0]==r for t in j[2:4])==Counter(inscritos),
                  f'Grupo {letra}: rodada {r} invalida')
        tab=tabela(inscritos,jogos,{})
        check([r[:8] for r in tab]==d['tabelas'][letra],f'Grupo {letra}: tabela divergente')
        sementes[letra+'1'],sementes[letra+'2']=(r[0] for r in tab[:2])
    oitavas=[]
    for p in OITAVAS:
        a,b=(sementes[k] for k in p.split())
        v=serie('Octavos de final',a,b)
        check(v[0][1:3]==[a,b],'Líder do grupo precisa decidir em casa')
        oitavas.append(v)
    o=[vencedor(v) for v in oitavas]
    quartas=[serie('Cuartos de Final',a,b) for a,b in zip(o[::2],o[1::2],strict=True)]
    q=[vencedor(v) for v in quartas]
    semis=[serie('Semifinales',a,b) for a,b in (q[:2],q[2:])]
    check([j[0][1:3] for j in [quartas[2],quartas[3],quartas[0],quartas[1],semis[1],semis[0]]]
          ==d['mandos_comprovados'],'Mandos oficiais divergentes')
    return {'sementes':sementes,'oitavas':oitavas,'quartas':quartas,'semis':semis,
            'jogos':125,'resultados_confirmados':120}


if __name__=='__main__':
    print(json.dumps(apurar(),ensure_ascii=False,indent=2))
