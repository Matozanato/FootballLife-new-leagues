"""Fase regular de 2026 da AUF e instruções de abertura e playoff da Divisional D."""
from collections import Counter
from datetime import date
import json
from pathlib import Path

DIR = Path(__file__).resolve().parent
AUF = json.loads((DIR/'divisional_d_2026.json').read_text('utf8'))
REGULAR, PLAYOFF, CID = 5120, 6144, 819
CAMPO = [c['id'] for c in AUF['clubes']]


def ordinal(dia):
    return (date.fromisoformat(dia) - date(2026, 1, 1)).days


def classificar(jogos):
    tabela = {i: [0, 0, 0] for i in CAMPO}
    for _, _, a, b, ga, gb, _ in jogos:
        for t, pro, contra in ((a, ga, gb), (b, gb, ga)):
            n = tabela[t]
            n[0] += 3 if pro > contra else int(pro == contra)
            n[1] += pro - contra
            n[2] += pro
    return sorted(tabela, key=tabela.get, reverse=True), tabela


def configuracao():
    jogos = AUF['jogos']
    grade = [REGULAR, 0x100 | 12, 11, 66]
    datas, ajustes, pares = [REGULAR, 11], [], set()
    for rodada in range(1, 12):
        itens = [j for j in jogos if j[0] == rodada]
        if Counter(t for j in itens for t in j[2:4]) != Counter(CAMPO):
            raise ValueError(f'Inscrição divergente na rodada {rodada}')
        base = min(ordinal(j[1]) for j in itens)
        if rodada > 1 and base <= datas[-1]:
            raise ValueError('Ordem das datas divergente')
        datas.append(base)
        for _, dia, a, b, *_ in itens:
            if a == b or frozenset((a,b)) in pares:
                raise ValueError('Duelo repetido')
            pares.add(frozenset((a,b)))
            grade.extend((rodada, a, b))
            if ordinal(dia) != base:
                ajustes.extend((REGULAR, a, b, base, ordinal(dia)))
    # Os cruzamentos de 27/29 de novembro foram publicados. A data-base é 27;
    # fases posteriores usam intervalos projetados para caber no ano esportivo.
    qf = ordinal('2026-11-27')
    chave = [REGULAR, PLAYOFF, 2026, 2, datas[2], 66, 1, 4, 12, *CAMPO]
    for dia, volta, sementes in [
        (qf, 0, [(4097,4104),(4100,4101),(4098,4103),(4099,4102)]),
        (qf+7, 0, [(32769,32770),(32771,32772)]),
        (qf+14, 0, [(32769,32770)]),
        (qf+21, qf+28, [(4097,32769)]),
    ]:
        chave.extend((dia, volta, len(sementes)|0x1000))
        for a,b in sementes:
            chave.extend((a,b))
    ordem, _ = classificar(jogos)
    for x,y in [(0,7),(1,6),(2,5)]:
        ajustes.extend((PLAYOFF,ordem[x],ordem[y],qf,qf+2))
    return grade,datas,ajustes,chave


def receita(original):
    linhas=original.decode('utf8').splitlines()
    g,d,a,k=configuracao()
    if any(l.startswith('league 5120 ') for l in linhas):
        raise ValueError('Regulamento já instalado')
    def numeros(it):
        return ' '.join(map(str,it))
    for pref, extra in [('xline fl26_swiss_br_dates ',d),('xline fl26_swiss_br_fixture_days ',a)]:
        i, = [i for i,l in enumerate(linhas) if l.startswith(pref)]
        linhas[i]+=' '+numeros(extra)
    linhas.extend([f'league {REGULAR} cid={CID} region=97 country=152 conf=4 slot=207 tier=4 promote=0 demote=0 clubs=12 legs=1 cal=1 kickoff={d[2]} name=Divisional D AUF',
                   'xline fl26_swiss_brgrid '+numeros(g),'xline fl26_swiss_brregional '+numeros(k),
                   f'lphase {REGULAR} {PLAYOFF} 2',f'lpname {PLAYOFF} Playoffs y final por el ascenso'])
    nl='\r\n' if b'\r\n' in original else '\n'
    return (nl.join(linhas)+nl).encode('utf8')
