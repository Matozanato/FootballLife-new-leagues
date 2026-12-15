"""Qualification routes that have published inputs and outputs."""
from nations import play, placed


def concacaf_2030(fifa_rank,first_winners,second_groups,final_groups,third_rank,playoff_winner):
    """Rankings are supplied in sporting order. The qualifying stage does not use guests/territories."""
    if len(fifa_rank)!=35 or len(set(fifa_rank))!=35:
        raise ValueError("São necessárias as 35 associações FIFA da Concacaf")
    first_pairs=list(zip(fifa_rank[13:24],reversed(fifa_rank[24:])))
    play(first_pairs,first_winners)
    pool=fifa_rank[:13]+list(first_winners)
    def groups_valid(groups,expected,field):
        if len(groups)!=expected or any(len(g)!=4 for g in groups) or {t for g in groups for t in g}!=set(field):
            raise ValueError("Classificação inclui equipe sem vaga")
    groups_valid(second_groups,6,pool)
    twelve=placed(second_groups,1)+placed(second_groups,2)
    groups_valid(final_groups,3,twelve)
    if len(third_rank)!=3 or set(third_rank)!=set(placed(final_groups,3)):
        raise ValueError("Repescagem sem os terceiros respectivos")
    play([third_rank[:2]],[playoff_winner])
    return placed(final_groups,1)+placed(final_groups,2),[playoff_winner]


def euro2028(winners,runners,unl_priority,hosts,expected_hosts):
    """Select final and playoff participants. UNL priority must follow Art. 16 eligibility and ranking."""
    if len(winners)!=12 or len(runners)!=12 or len(set(winners+runners))!=24:
        raise ValueError("São necessários doze campeões e doze vices distintos")
    if set(hosts)!=set(expected_hosts) or len(hosts)!=4 or len(set(hosts))!=4:
        raise ValueError("Federações anfitriãs divergentes")
    if len(unl_priority)!=len(set(unl_priority)):
        raise ValueError("Prioridade duplicada na Nations League")
    direct=winners+runners[:8]
    reserved=[t for t in hosts if t not in direct][:2]
    direct=direct+reserved
    waiting=[t for t in runners[8:] if t not in direct]
    remaining=24-len(direct)
    required={2:8,3:12,4:8}[remaining]
    waiting.extend([t for t in unl_priority if t not in direct and t not in waiting][:required-len(waiting)])
    if len(waiting)!=required:
        raise ValueError("Prioridade da Nations League insuficiente")
    return {"diretas":direct,"playoffs":waiting,"vagas_restantes":remaining}


def european_2030_leagues(next_unl):
    if set(next_unl)!=set("ABC") or [len(next_unl[k]) for k in "ABC"] not in ([18,18,18],[18,18,19]):
        raise ValueError("Composição da próxima Nations League inválida")
    low=list(next_unl["C"])
    high=list(next_unl["A"])+list(next_unl["B"])
    if len(set(high+low))!=len(high+low):
        raise ValueError("Seleção em duas ligas")
    return high,low


def unl_playoff_priority(groups,ranking):
    """EURO 2028 Art. 16.02, filtered for availability once the qualifying groups finish."""
    teams=[t for gs in groups.values() for g in gs for t in g]
    if len(teams)!=len(set(teams)) or set(ranking)!=set(teams) or len(ranking)!=len(teams):
        raise ValueError("Classificação global da UEFA incompleta")
    leaders={g[0] for level in "ABC" for g in groups[level]}
    best_d=min((g[0] for g in groups["D"]),key=ranking.index)
    priority=[t for t in ranking if t in leaders]+[best_d]
    return priority+[t for t in ranking if t not in priority]
