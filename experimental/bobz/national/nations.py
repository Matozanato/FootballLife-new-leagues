"""Paths between the Nations Leagues, the 2027 Gold Cup and the 2028 Copa América."""
from itertools import combinations
from mundial import partition, stats

def order_within(eligible, merit):
    if len(merit)!=len(set(merit)) or not set(eligible)<=set(merit):
        raise ValueError("Ranking intergrupos sem cobertura dos participantes")
    return [t for t in merit if t in eligible]


def standings_valid(groups, required_sizes, members):
    if set(groups)!=set(required_sizes):
        raise ValueError("Ligas ausentes")
    all_teams=[]
    for level, shape in required_sizes.items():
        if list(map(len,groups[level])) != shape:
            raise ValueError(f"Grupos incompletos na liga {level}")
        all_teams.extend(t for g in groups[level] for t in g)
    if len(all_teams)!=len(set(all_teams)) or set(all_teams)!=set(members):
        raise ValueError("Participante repetido ou fora da edição")


def placed(groups,place):
    return [g[place-1] for g in groups]


def play(pairs,winners):
    if len(winners)!=len(pairs) or any(w not in p or len(set(p))!=2 for w,p in zip(winners,pairs)):
        raise ValueError("Vencedor sem vínculo com seu confronto")
    return [next(t for t in p if t!=w) for p,w in zip(pairs,winners)]


def drawn(candidates,pairs):
    left,right=map(set,candidates)
    if len(pairs)!=len(left) or {a for a,b in pairs}!=left or {b for a,b in pairs}!=right:
        raise ValueError("Sorteio não respeita vagas de origem")


def uefa_transition(groups,merit,ab_pairs,ab_winners,bc_pairs,bc_winners,members):
    standings_valid(groups,{"A":[4]*4,"B":[4]*4,"C":[4]*4,"D":[3]*2},members)
    a,b,c,d=(groups[x] for x in "ABCD")
    third=order_within(placed(a,3),merit)
    fourth=order_within(placed(a,4),merit)
    drawn((third[2:]+fourth[:2],placed(b,2)),ab_pairs)
    drawn((placed(b,4),placed(c,2)),bc_pairs)
    ab_losers=play(ab_pairs,ab_winners)
    bc_losers=play(bc_pairs,bc_winners)
    new_a=placed(a,1)+placed(a,2)+third[:2]+placed(b,1)+list(ab_winners)
    new_b=fourth[2:]+ab_losers+placed(b,3)+placed(c,1)+list(bc_winners)
    new_c=bc_losers+placed(c,3)+placed(c,4)+[t for g in d for t in g]
    return {"A":new_a,"B":new_b,"C":new_c},(placed(a,1),placed(a,2))


def uefa_2028_matches(group):
    if len(group)!=6 or len(set(group))!=6:
        raise ValueError("Seis participantes em pares de pote necessários")
    # Two same-pot opponents play twice. Four cross-pot opponents each play once.
    games=[]
    for i,j in combinations(range(6),2):
        if i//2==j//2:
            games.extend([(group[i],group[j]),(group[j],group[i])])
        else:
            home,away=(i,j) if (i+j)%2 else (j,i)
            games.append((group[home],group[away]))
    return games


def concacaf_routes(groups,merit,seeded,members,previous=None):
    all_members=set(members)
    if len(seeded)!=4 or len(set(seeded))!=4 or not set(seeded)<=all_members:
        raise ValueError("Cabeças de chave inválidos")
    standings_valid(groups,{"A":[6,6],"B":[4]*4,"C":[3]*3},all_members-set(seeded))
    if previous:
        for level in "ABC":
            actual={t for g in groups[level] for t in g}
            if level=="A":
                actual.update(seeded)
            if actual!=set(previous[level]):
                raise ValueError("Sorteio perdeu acesso, rebaixamento ou divisão anterior")
    a,b,c=(groups[x] for x in "ABC")
    a1=order_within(placed(a,1),merit); a2=order_within(placed(a,2),merit)
    qf=list(zip(reversed(seeded),a1+a2))
    a5=order_within(placed(a,5),merit); a6=order_within(placed(a,6),merit)
    c1=order_within(placed(c,1),merit); c2=order_within(placed(c,2),merit)
    playin=list(zip(a5+a6,[c2[0],*reversed(c1)]))
    b1=placed(b,1); b4=placed(b,4); up_c=c1+c2[:1]
    levels={k:{t for g in groups[k] for t in g} for k in "ABC"}
    next_levels={"A":levels["A"].union(seeded,set(b1))-set(a5+a6),
                 "B":(levels["B"]-set(b1+b4)).union(a5+a6,up_c),
                 "C":(levels["C"]-set(up_c)).union(b4)}
    return {"quartas_A":qf,"play_in_AC":playin,"diretas_B":b1,
            "preliminares_por_grupo":placed(a,3)+placed(a,4)+order_within(placed(b,2),merit)[:2],
            "finais_B":b1,"finais_C":up_c,"proxima_edicao":{k:sorted(v) for k,v in next_levels.items()}}


def gold_prelims(routes,qf_winners,playin_winners,ranking):
    eliminated=play(routes["quartas_A"],qf_winners)
    play(routes["play_in_AC"],playin_winners)
    ordered=order_within(eliminated+routes["preliminares_por_grupo"]+list(playin_winners),ranking)
    if len(ordered)!=14:
        raise ValueError("Preliminares da Copa Ouro precisam de 14 participantes")
    return list(qf_winners)+routes["diretas_B"],list(zip(ordered[:7],reversed(ordered[7:])))


def gold_field(direct,pairs,winners,guest):
    play(pairs,winners)
    teams=[*direct,*winners,guest]
    if len(teams)!=16 or len(set(teams))!=16:
        raise ValueError("São oito vagas diretas, sete de preliminares e uma convidada")
    return teams


def validate_gold_groups(teams,groups,fixtures,pots):
    if len(teams)!=16 or len(set(teams))!=16 or len(groups)!=2 or len(pots)!=8 or any(len(p)!=2 for p in pots):
        raise ValueError("Composição da Copa Ouro inválida")
    if set.union(*(set(p) for p in pots))!=set(teams) or len(fixtures)!=2:
        raise ValueError("Potes ou matriz incompletos")
    if len({t for g in groups for t in g})!=16 or set().union(*map(set,groups))!=set(teams):
        raise ValueError("Grupos da Copa Ouro divergentes")
    for g,games in zip(groups,fixtures):
        if len(g)!=8 or any(len(set(p)&set(g))!=1 for p in pots) or len(games)!=16:
            raise ValueError("Sorteio ou calendário inválido")
        band={t:i//2 for i,p in enumerate(pots) for t in p}
        for team in g:
            opp=[b if a==team else a for a,b in games if team in (a,b)]
            if (len(opp)!=4 or team in opp or not set(opp)<=set(g) or len(set(opp))!=4
                    or {band[t] for t in opp}!=set(range(4))):
                raise ValueError("Confrontos incompatíveis com as quatro faixas")


def copa_field(gold_teams,overall_order,eligible,guest,base,slots=6,positions=None):
    if len(gold_teams)!=16 or len(overall_order)!=16 or set(overall_order)!=set(gold_teams):
        raise ValueError("Classificação da Copa Ouro não corresponde à edição")
    available=[t for t in overall_order if t in eligible and t!=guest]
    positions=list(range(1,slots+1)) if positions is None else positions
    if len(positions)!=6 or len(set(positions))!=6 or any(type(i) is not int or not 1<=i<=len(available) for i in positions):
        raise ValueError("Posições de qualificação inválidas")
    invited=[available[i-1] for i in positions]
    if len(base)!=10 or len(set(base))!=10 or len(invited)!=6 or slots!=6 or set(invited)&set(base):
        raise ValueError("Seis representantes elegíveis da Concacaf necessários")
    return sorted(base)+invited


def copa_standings(group,games,discipline=None,draw_order=None):
    if len(group)!=4 or len(set(group))!=4 or len(games)!=6 or {frozenset((a,b)) for a,b,_,_ in games}!={frozenset(p) for p in combinations(group,2)}:
        raise ValueError("Grupo da Copa América incompleto")
    if any(type(v) is not int or v<0 for _,_,x,y in games for v in (x,y)):
        raise ValueError("Placar inválido")
    all_stats=stats(group,games)
    ordered=[]
    for tied in partition(group,lambda t:all_stats[t]):
        mini=stats(tied,games)
        for rem in partition(tied,lambda t:mini[t]):
            if len(rem)==1:
                ordered+=rem
                continue
            if not discipline or any(t not in discipline for t in rem):
                raise ValueError("Cartões vermelhos e amarelos necessários")
            for last in partition(rem,lambda t:tuple(-v for v in discipline[t])):
                if len(last)>1:
                    if not draw_order or not set(last)<=set(draw_order) or len(set(draw_order))!=len(draw_order):
                        raise ValueError("Sorteio oficial de desempate necessário")
                    last=sorted(last,key=draw_order.index)
                ordered+=last
    return ordered


def copa_quarters(teams,groups,games,discipline=None,lot=None):
    if len(teams)!=16 or len(set(teams))!=16 or set(groups)!=set("ABCD") or set.union(*(set(g) for g in groups.values()))!=set(teams):
        raise ValueError("Participantes da Copa América fora das vagas de origem")
    a,b,c,d=(copa_standings(groups[k],games[k],discipline,lot) for k in "ABCD")
    return [(a[0],b[1]),(b[0],a[1]),(c[0],d[1]),(d[0],c[1])]
