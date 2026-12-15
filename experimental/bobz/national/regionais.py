"""Rebuild the regional championships from results and keep the qualification links across editions."""
from itertools import combinations

from mundial import partition, stats, resolve_match
from nations import concacaf_routes, gold_prelims, validate_gold_groups, copa_field

def ranked(group, games, discipline=None, lot=None):
    table=stats(group,games)
    result=[]
    for tied in partition(group,lambda t:table[t]):
        mini=stats(tied,games)
        def tie_key(t):
            if len(tied)>2:
                return tuple(mini[t])
            away=sum(y for h,a,x,y in games if a==t and h in tied)
            return mini[t][0],away
        for rem in partition(tied,tie_key):
            if len(rem)==1:
                result+=rem
                continue
            if discipline is None or not set(rem)<=discipline.keys():
                raise ValueError("Pontos disciplinares necessários")
            for last in partition(rem,lambda t:-discipline[t]):
                if len(last)>1:
                    if lot is None or len(set(lot))!=len(lot) or not set(last)<=set(lot):
                        raise ValueError("Sorteio de desempate necessário")
                    last.sort(key=lot.index)
                result+=last
    return result


def two_legs(pair,games,away_goals,extra=None,penalties=None):
    a,b=pair
    related=[r for r in games if set(r[:2])==set(pair)]
    if len(related)!=2:
        raise ValueError("São necessárias exatamente as duas partidas da série")
    legs={(h,v):(x,y) for h,v,x,y in related}
    if set(legs)!={(a,b),(b,a)} or any(type(v) is not int or v<0 for g in legs.values() for v in g):
        raise ValueError("São necessárias as duas partidas da série")
    x,y=legs[a,b]
    z,w=legs[b,a]
    if x+w!=y+z:
        return a if x+w>y+z else b
    if away_goals and w!=y:
        return a if w>y else b
    if extra is None:
        raise ValueError("Faltou desempate da série")
    return resolve_match(pair,*extra,penalties)[0]


def cnl_2026(games,prelim_ranking,draws,seeded,members):
    if len(games)!=106 or any(type(v) is not int or v<0 for a,b,x,y in games for v in (x,y)):
        raise ValueError("Esperados os 106 placares até novembro")
    groups={}
    all_stats={}
    group_games=0
    for level,draw in draws.items():
        groups[level]=[]
        for seeds in draw:
            teams=list(seeds)
            rows=[r for r in games if r[0] in teams and r[1] in teams]
            expected={"A":4,"B":6,"C":4}[level]
            if any(sum(t in r[:2] for r in rows)!=expected for t in teams):
                raise ValueError("Rodadas incompletas")
            if level in "BC" and {(h,a) for h,a,x,y in rows}!={(h,a) for h in teams for a in teams if h!=a}:
                raise ValueError("Turno e returno incompletos")
            group_games+=len(rows)
            groups[level].append(ranked(teams,rows))
            all_stats.update(stats(teams,rows))
    if group_games!=90:
        raise ValueError("Esperados 90 jogos de grupos")
    merit=[t for subset in partition(all_stats,lambda t:all_stats[t]) for t in subset]
    # The 2026 snapshot has no tie in the criteria determining a route.
    for level,places in (("A",[0,1,4,5]),("B",[1]),("C",[0,1])):
        for i in places:
            cohort=[all_stats[g[i]] for g in groups[level]]
            if len(set(map(tuple,cohort)))!=len(cohort):
                raise ValueError("Critério adicional no ranking intergrupos necessário")
    routes=concacaf_routes(groups,merit,seeded,members)
    winners=[two_legs(p,games,True) for p in routes["quartas_A"]]
    playin=[two_legs(p,games,True) for p in routes["play_in_AC"]]
    direct,prelim=gold_prelims(routes,winners,playin,prelim_ranking)
    return {"classificacoes":groups,"diretas":direct,"preliminares":prelim,"divisoes_2028":routes["proxima_edicao"],
            "finalistas_A":winners,"finalistas_B":routes["finais_B"],"finalistas_C":routes["finais_C"]}


def knockout(pairs,scores):
    if len(pairs)!=len(scores):
        raise ValueError("Quantidade de resultados incompatível")
    wins=[]
    losses=[]
    for pair,(a,b,x,y,px,py) in zip(pairs,scores):
        if set(pair)!={a,b} or len(set(pair))!=2:
            raise ValueError("Resultado de outra partida")
        w,l=resolve_match((a,b),x,y,(px,py))
        wins.append(w)
        losses.append(l)
    return wins,losses


def finals(semi,scores,bronze=False):
    wins,losses=knockout(semi,scores[:2])
    if len(wins)!=2 or len(scores)!=(4 if bronze else 3):
        raise ValueError("Semifinais ou finais incompletas")
    third=knockout([losses],scores[2:3])[0] if bronze else []
    winner,runner=knockout([wins],scores[-1:])
    return winner+runner+third


def gold_finish(teams,groups,pots,group_games,qf,semis,knockout_scores,eligible,merit,guest,base,discipline=None,lot=None,positions=None):
    fixtures=[[(a,b) for a,b,x,y in rows] for rows in group_games]
    validate_gold_groups(teams,groups,fixtures,pots)
    if any(type(v) is not int or v<0 for rows in group_games for h,a,x,y in rows for v in (x,y)):
        raise ValueError("Placar inválido")
    order=[ranked(g,rows,discipline,lot) for g,rows in zip(groups,group_games)]
    # The final published bracket may supply either within-group or crossover QFs.
    tops={g[i] for g in order for i in (0,1)}
    lows={g[i] for g in order for i in (2,3)}
    if len(qf)!=4 or {a for a,b in qf}!=tops or {b for a,b in qf}!=lows:
        raise ValueError("Quartas incompatíveis com as classificações")
    winners,eliminated=knockout(qf,knockout_scores[:4])
    if len(semis)!=2 or {t for p in semis for t in p}!=set(winners):
        raise ValueError("Semifinais incompatíveis com as quartas")
    podium=finals(semis,knockout_scores[4:])
    def ordered(ts):
        if len(set(merit))!=len(merit) or not set(ts)<=set(merit):
            raise ValueError("Ranking entre eliminados ausente")
        return sorted(ts,key=merit.index)
    overall=podium+ordered(set(winners)-set(podium))+ordered(eliminated)+ordered([t for g in order for t in g[4:]])
    return {"campeao":podium[0],"classificacao":overall,"vagas_copa_america":copa_field(teams,overall,eligible,guest,base,positions=positions)}


def uefa_groups(draw,matches,discipline=None,access=None):
    """UEFA Nations League Art. 15. Group lookup checks dates and both legs of every matchup."""
    from datetime import date
    result={}
    occupied=set()
    seen=0
    for league,drawn in draw.items():
        result[league]=[]
        for i,group in enumerate(drawn,1):
            teams=group.split() if isinstance(group,str) else group
            tag=f"{league}{i}"
            fixtures=[]
            for day,g,h,a,x,y in matches:
                if g!=tag:
                    continue
                if any(type(v) is not int or v<0 for v in (x,y)):
                    raise ValueError("Placar UEFA inválido")
                for t in (h,a):
                    key=date.fromisoformat(day),t
                    if key in occupied:
                        raise ValueError("Duas partidas no mesmo dia para uma seleção")
                    occupied.add(key)
                fixtures.append((h,a,x,y))
            if len(fixtures)!=len(teams)*(len(teams)-1) or {(h,a) for h,a,x,y in fixtures}!={(h,a) for h in teams for a in teams if h!=a}:
                raise ValueError("Calendário UEFA incompleto")
            seen+=len(fixtures)
            full=stats(teams,fixtures)
            def secondary(t):
                away=[(x,y) for h,a,x,y in fixtures if a==t]
                won=sum((x>y and h==t) or (y>x and a==t) for h,a,x,y in fixtures)
                return (*full[t][1:],sum(y for x,y in away),won,sum(y>x for x,y in away))
            def resolve(tied):
                if len(tied)==1:
                    return tied
                mini=stats(tied,fixtures)
                sets=partition(tied,lambda t:mini[t])
                if len(sets)>1:
                    return [t for sub in sets for t in resolve(sub)]
                ordered=[]
                for sub in partition(tied,secondary):
                    if len(sub)==1:
                        ordered+=sub
                        continue
                    if discipline is None or not set(sub)<=discipline.keys():
                        raise ValueError("Cartões necessários ao desempate da UEFA")
                    for last in partition(sub,lambda t:-discipline[t]):
                        if len(last)>1:
                            if not access or not set(last)<=set(access):
                                raise ValueError("Lista de acesso UEFA necessária")
                            last.sort(key=access.index)
                        ordered+=last
                return ordered
            result[league].append([t for cohort in partition(teams,lambda t:full[t][0]) for t in resolve(cohort)])
    if seen!=len(matches):
        raise ValueError("Partida UEFA fora do sorteio")
    return result
