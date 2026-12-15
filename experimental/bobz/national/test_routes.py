"""Synthetic promotion and continental qualification routes."""
from itertools import combinations
import unittest
import eliminatorias as q
import nations as n
import regionais as r


def field(sizes):
    groups = {}
    members = []
    for level, (count, size) in sizes.items():
        groups[level] = [[f"{level}-{i}-{j}" for j in range(size)] for i in range(count)]
        members.extend(t for group in groups[level] for t in group)
    return groups, members


class Routes(unittest.TestCase):
    def test_europe(self):
        groups, keys = field(dict(A=(4, 4), B=(4, 4), C=(4, 4), D=(2, 3)))
        third = n.placed(groups["A"], 3)
        fourth = n.placed(groups["A"], 4)
        ab = list(zip(third[2:] + fourth[:2], n.placed(groups["B"], 2)))
        bc = list(zip(n.placed(groups["B"], 4), n.placed(groups["C"], 2)))
        levels, seeds = n.uefa_transition(groups, keys, ab, [a for a,b in ab],
                                          bc, [b for a,b in bc], keys)
        self.assertEqual([len(levels[k]) for k in "ABC"], [18, 18, 18])
        self.assertCountEqual(sum(levels.values(), []), keys)
        self.assertEqual(len(seeds[0]), 4)
        high, low = q.european_2030_leagues(levels)
        self.assertEqual((len(high), len(low)), (36, 18))
        priority = q.unl_playoff_priority(groups, keys)
        hosts = keys[-4:]
        result = q.euro2028(keys[:12], keys[12:24], priority, hosts, set(hosts))
        self.assertEqual((len(result["diretas"]), len(result["playoffs"])), (22, 8))
        group = levels["A"][:6]
        games = n.uefa_2028_matches(group)
        self.assertEqual(len(games), 18)
        for t in group:
            self.assertEqual(sum(a == t for a,b in games), 3)
            self.assertEqual(sum(b == t for a,b in games), 3)

    def test_qualifiers(self):
        ranking = [f"R{i}" for i in range(35)]
        second = [ranking[i:i+4] for i in range(0,24,4)]
        advanced = n.placed(second,1) + n.placed(second,2)
        final = [advanced[i:i+4] for i in range(0,12,4)]
        third = n.placed(final,3)
        direct, playoff = q.concacaf_2030(ranking, ranking[13:24], second, final, third, third[0])
        self.assertEqual(len(direct), 6)
        self.assertEqual(playoff, [third[0]])
        with self.assertRaises(ValueError):
            q.concacaf_2030(ranking, ranking[13:24], second, final, third, third[2])

    def test_americas(self):
        groups, keys = field(dict(A=(2, 6), B=(4, 4), C=(3, 3)))
        seeds = [f"S{i}" for i in range(4)]
        keys += seeds
        routes = n.concacaf_routes(groups, keys, seeds, keys)
        self.assertCountEqual(sum(routes["proxima_edicao"].values(), []), keys)
        with self.assertRaises(ValueError):
            n.concacaf_routes(groups, keys, seeds, keys, routes["proxima_edicao"])
        direct, pairs = n.gold_prelims(routes, [a for a,b in routes["quartas_A"]],
                                       [a for a,b in routes["play_in_AC"]], keys)
        gold = n.gold_field(direct, pairs, [a for a,b in pairs], "guest")
        pots = list(zip(gold[::2], gold[1::2]))
        pools = [gold[::2], gold[1::2]]
        fixtures = [[(g[i],g[j]) for i,j in combinations(range(8),2)
                     if i//2 == j//2 or i%2 == j%2] for g in pools]
        n.validate_gold_groups(gold, pools, fixtures, pots)
        base = [f"X{i}" for i in range(10)]
        copa = n.copa_field(gold, gold[::-1], keys + ["guest"], "guest", base)
        self.assertNotIn("guest", copa)
        draw = {k: copa[i*4:i*4+4] for i,k in enumerate("ABCD")}
        games = {k: [(a,b,1,0) for a,b in combinations(g,2)] for k,g in draw.items()}
        quarters = n.copa_quarters(copa, draw, games)
        self.assertEqual(quarters[0], (copa[0], copa[5]))
        a,b = quarters[0]
        legs = [(a,b,1,0),(b,a,2,1)]
        self.assertEqual(r.two_legs((a,b), legs, True), a)
        with self.assertRaises(ValueError):
            r.two_legs((a,b), legs, False)


if __name__ == "__main__":
    unittest.main()
