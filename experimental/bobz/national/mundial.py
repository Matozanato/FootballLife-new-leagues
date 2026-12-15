"""Experimental BobZ96 48-team tournament rules. Team keys are association codes."""

from itertools import combinations, groupby


GROUPS = "ABCDEFGHIJKL"
DIRECT = {"AFC": 8, "CAF": 9, "CONCACAF": 6, "CONMEBOL": 6, "OFC": 1, "UEFA": 16}
OPENING = ("2A 2B","1E 3E","1F 2C","1C 2F","1I 3I","2E 2I","1A 3A","1L 3L",
           "1D 3D","1G 3G","2K 2L","1H 2J","1B 3B","1J 2H","1K 3K","2D 2G")
ROUNDS = [(74,77),(73,75),(76,78),(79,80),(83,84),(81,82),(86,88),(85,87),
          (89,90),(93,94),(91,92),(95,96),(97,98),(99,100),(-101,-102),(101,102)]


def qualification(year, associations, direct, hosts, playoff, bracket, winners, playoff_slots, host_editions):
    """Use sporting qualifiers from the confederations and the scores' winners for four play-off ties."""
    if year not in host_editions or set(hosts) != host_editions[year] or len(hosts) != len(set(hosts)):
        raise ValueError("Anfitriões da edição inconsistentes")
    if set(direct) != set(DIRECT) or set(playoff_slots) != set(DIRECT) or sum(playoff_slots.values()) != 6:
        raise ValueError("Distribuição das vagas inconsistente")
    if year == 2026 and playoff_slots != {"AFC":1,"CAF":1,"CONCACAF":2,"CONMEBOL":1,"OFC":1,"UEFA":0}:
        raise ValueError("Distribuição da repescagem de 2026 inválida")
    teams = list(hosts)
    for conf,n in DIRECT.items():
        conf_hosts = sum(associations[t] == conf for t in hosts)
        if len(direct[conf]) != n-conf_hosts or any(associations[t]!=conf for t in direct[conf]):
            raise ValueError(f"Vagas diretas de {conf} inconsistentes")
        teams.extend(direct[conf])
        if sum(associations[t] == conf for t in playoff) != playoff_slots[conf]:
            raise ValueError("Repescagem fora das cotas")
    if len(playoff)!=6 or len(set(teams+list(playoff)))!=52 or len(bracket)!=2 or len(winners)!=2:
        raise ValueError("Seleções de origem duplicadas ou ausentes")
    if {t for path in bracket for t in path}!=set(playoff) or any(len(p)!=3 for p in bracket):
        raise ValueError("Chaves de repescagem incoerentes")
    for (a,b,seed),(semi,final) in zip(bracket,winners):
        if semi not in (a,b) or final not in (semi,seed):
            raise ValueError("Resultado de repescagem sem vínculo com a partida")
        teams.append(final)
    return teams


def validate_draw(groups, qualified, conf, pots, hosts):
    if set(groups)!=set(GROUPS) or len(qualified)!=48 or len(set(qualified))!=48:
        raise ValueError("Precisam ser doze grupos e 48 classificados distintos")
    if len(pots)!=4 or any(len(p)!=12 for p in pots) or set.union(*(set(p) for p in pots)) != set(qualified):
        raise ValueError("Potes incompletos")
    if {t for g in groups.values() for t in g}!=set(qualified):
        raise ValueError("Participantes do sorteio divergentes")
    for g,teams in groups.items():
        if len(teams)!=4 or any(len(set(teams)&set(p))!=1 for p in pots):
            raise ValueError(f"Distribuição de potes no grupo {g}")
        if g in hosts and teams[0]!=hosts[g]:
            raise ValueError(f"Posição do anfitrião no grupo {g}")
        associations=[conf[t] for t in teams]
        if not 1<=associations.count("UEFA")<=2 or any(associations.count(c)>1 for c in DIRECT if c!="UEFA"):
            raise ValueError(f"Distribuição de confederações no grupo {g}")


def partition(teams,key):
    return [list(rows) for _,rows in groupby(sorted(teams,key=key,reverse=True),key)]


def stats(teams,matches):
    table={t:[0,0,0] for t in teams}
    for h,a,x,y in matches:
        if h not in table or a not in table:
            continue
        for team,gf,ga in ((h,x,y),(a,y,x)):
            s=table[team]
            s[0]+=3 if gf>ga else int(gf==ga)
            s[1]+=gf-ga
            s[2]+=gf
    return table


def ranking(teams,matches,conduct,ranks):
    if len(teams)!=4 or len(set(teams))!=4 or len(matches)!=6 or {
        frozenset((h,a)) for h,a,_,_ in matches} != {frozenset(p) for p in combinations(teams,2)}:
        raise ValueError("Grupo sem todos os seis confrontos")
    if any(type(x) is not int or x<0 for _,_,x1,x2 in matches for x in (x1,x2)):
        raise ValueError("Placar de grupo inválido")
    all_stats=stats(teams,matches)
    def resolve(tied):
        if len(tied)==1:
            return tied
        mini=stats(tied,matches)
        parts=partition(tied,lambda t:mini[t])
        if len(parts)>1:
            return [t for subset in parts for t in resolve(subset)]
        ordered=[]
        for subset in partition(tied,lambda t:all_stats[t][1:]):
            if len(subset)==1:
                ordered.extend(subset)
                continue
            if not all(t in conduct for t in subset):
                raise ValueError("Pontuações disciplinares necessárias para o empate")
            for rem in partition(subset,lambda t:conduct[t]):
                if len(rem)>1:
                    if not all(t in ranks and ranks[t] for t in rem):
                        raise ValueError("Histórico dos rankings FIFA necessário")
                    keys=[tuple(ranks[t]) for t in rem]
                    if len(set(keys))!=len(keys) or len({len(k) for k in keys})!=1:
                        raise ValueError("Ranking histórico insuficiente")
                    rem=sorted(rem,key=lambda t:ranks[t])
                ordered.extend(rem)
        return ordered
    return [t for pts in partition(teams,lambda t:all_stats[t][0]) for t in resolve(pts)],all_stats


def round32(groups,results,third_routes,conduct=None,ranks=None):
    conduct=conduct or {}
    ranks=ranks or {}
    if set(groups)!=set(GROUPS) or len({t for ts in groups.values() for t in ts})!=48:
        raise ValueError("Grupos incompletos ou seleção repetida")
    ordered,third_stats={},{}
    for g in GROUPS:
        ordered[g],table=ranking(groups[g],results[g],conduct,ranks)
        third_stats[g]=table[ordered[g][2]]
    selected=[]
    for tied in partition(GROUPS,lambda g:third_stats[g]):
        if len(selected)+len(tied)<=8:
            selected+=tied
        elif len(selected)<8:
            if any(ordered[g][2] not in conduct for g in tied):
                raise ValueError("Desempate disciplinar necessário no corte dos terceiros")
            for sub in partition(tied,lambda g:conduct[ordered[g][2]]):
                slots=8-len(selected)
                if not slots:
                    break
                if len(sub)>slots:
                    if any(not ranks.get(ordered[g][2]) for g in sub):
                        raise ValueError("Ranking FIFA necessário no corte dos terceiros")
                    rkeys=[tuple(ranks[ordered[g][2]]) for g in sub]
                    if len({len(k) for k in rkeys})!=1:
                        raise ValueError("Séries históricas de ranking incompletas")
                    sub=sorted(sub,key=lambda g:ranks[ordered[g][2]])
                    if ranks[ordered[sub[slots-1]][2]]==ranks[ordered[sub[slots]][2]]:
                        raise ValueError("Ranking anterior necessário no corte dos terceiros")
                selected+=sub[:slots]
    key = ''.join(sorted(selected))
    third_map = third_routes.get(key, {})
    if (set(third_map) != set("ABDEGIKL") or set(third_map.values()) != set(selected)
            or any(g == t for g, t in third_map.items())):
        raise ValueError("Missing or invalid third-place route for " + key)
    def resolve(ref):
        pos,g=ref
        return ordered[third_map[g] if pos=="3" else g][int(pos)-1]
    return {73+i:tuple(resolve(r) for r in refs.split()) for i,refs in enumerate(OPENING)}


def next_match(number,results):
    if not 89<=number<=104:
        raise ValueError("Número de jogo eliminatório inválido")
    a,b=ROUNDS[number-89]
    return results[abs(a)][int(a<0)],results[abs(b)][int(b<0)]


def resolve_match(pair,x,y,penalties=None):
    if any(type(v) is not int or v<0 for v in (x,y)):
        raise ValueError("Placar eliminatório ausente")
    if x==y:
        if penalties is None or len(penalties)!=2 or any(type(v) is not int or v<0 for v in penalties) or penalties[0]==penalties[1]:
            raise ValueError("Desempate por pênaltis necessário")
        x,y=penalties
    elif penalties is not None and any(v is not None for v in penalties):
        raise ValueError("Pênaltis incompatíveis com partida decidida no placar")
    return pair if x>y else tuple(reversed(pair))

def draw_groups(qualified,conf,pots,hosts,seed,top_pairs=()):
    """Draw already-qualified teams; ranked playoff placeholders can be resolved before calling."""
    from random import Random
    rng=Random(seed)
    if len(pots)!=4 or any(len(p)!=12 for p in pots) or len(set(qualified))!=48 or set.union(*map(set,pots))!=set(qualified):
        raise ValueError("Participantes ou potes inconsistentes")
    if not set(hosts)<=set(GROUPS) or len(set(hosts.values()))!=len(hosts) or not set(hosts.values())<=set(pots[0]):
        raise ValueError("Cabeças de chave anfitriões inválidos")
    groups={g:[] for g in GROUPS}
    positions={}
    side=lambda g:g in "DEFGHI"
    mates={a:b for a,b in top_pairs} | {b:a for a,b in top_pairs}
    def choices(t):
        result=[]
        for g,bag in groups.items():
            if len(bag)!=pot_no or (pot_no==0 and g in hosts and hosts[g]!=t):
                continue
            if t in hosts.values() and hosts.get(g)!=t:
                continue
            if t in mates and mates[t] in positions and side(positions[mates[t]])==side(g):
                continue
            ids=[conf[j] for j in bag]
            if ids.count(conf[t]) >= (2 if conf[t]=="UEFA" else 1):
                continue
            if pot_no==3 and "UEFA" not in ids and conf[t]!="UEFA":
                continue
            result.append(g)
        rng.shuffle(result)
        return result
    # Restart completed earlier pots if they leave no legal allocation in a later pot.
    for attempt in range(128):
        for g in groups:
            groups[g].clear()
        positions.clear()
        for pot_no,pot in enumerate(pots):
            def place(left):
                if not left:
                    return True
                opts=[(t,choices(t)) for t in left]
                for kind in {conf[t] for t in left}:
                    available = {g for t, options in opts if conf[t] == kind for g in options}
                    if len(available) < sum(conf[t] == kind for t in left):
                        return False
                t,allowed=min(opts,key=lambda row:len(row[1]))
                for g in allowed:
                    groups[g].append(t); positions[t]=g
                    if place([other for other in left if other!=t]):
                        return True
                    groups[g].pop(); del positions[t]
                return False
            shuffled=list(pot)
            rng.shuffle(shuffled)
            if not place(shuffled):
                break
        else:
            validate_draw(groups,qualified,conf,pots,hosts)
            return groups
    raise ValueError("Nenhum sorteio compatível encontrado para os potes e restrições")


def eligible(members,competition,reserved):
    if competition in ("nations_league_concacaf","copa_ouro"):
        return set(members)
    if competition in ("mundial_fifa","eliminatorias_fifa","copa_america_2028_confirmadas"):
        return {code for code,r in members.items() if r["nativo"] and code not in reserved}
    raise ValueError("Competição sem política de filiação conhecida")


def verify_entries(members,competition,codes,reserved):
    allowed=eligible(members,competition,reserved)
    if len(set(codes))!=len(codes) or not set(codes)<=allowed:
        raise ValueError("Equipe repetida ou sem elegibilidade para "+competition)
    return [members[t]["team_id_fixture"] for t in codes]
