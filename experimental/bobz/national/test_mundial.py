"""Synthetic tournament using the BobZ96 qualification and bracket engine."""
from itertools import combinations
import unittest
import mundial as m


class Cup(unittest.TestCase):
    def test_cycle(self):
        direct = {c: [f"T{i}-{n}" for n in range(count)]
                  for i, (c, count) in enumerate(m.DIRECT.items())}
        conf = {team: c for c, rows in direct.items() for team in rows}
        hosts = [direct["UEFA"].pop() for _ in range(3)]
        slots = dict(zip(m.DIRECT, (1, 1, 2, 1, 1, 0)))
        playoff = [f"P{i}-{n}" for i, c in enumerate(slots) for n in range(slots[c])]
        conf.update(zip(playoff, [c for c in slots for _ in range(slots[c])]))
        paths = [playoff[:3], playoff[3:]]
        winners = [(a, a) for a, b, seed in paths]
        args = (2026, conf, direct, hosts, playoff, paths)
        field = m.qualification(*args, winners, slots, {2026: set(hosts)})
        with self.assertRaises(ValueError):
            m.qualification(*args, winners[::-1], slots, {2026: set(hosts)})
        pots = [hosts + direct["UEFA"][:9], direct["CAF"] + direct["CONCACAF"][:3],
                direct["AFC"] + direct["UEFA"][9:],
                direct["CONMEBOL"] + direct["CONCACAF"][3:] + direct["OFC"] + [f for _, f in winners]]
        fixed = dict(zip("ABC", hosts))
        groups = m.draw_groups(field, conf, pots, fixed, seed=17)
        m.validate_draw(groups, field, conf, pots, fixed)
        games = {g: [(a, b, 1, 0) for a, b in combinations(group, 2)]
                 for g, group in groups.items()}
        conduct = {group[2]: -i for i, group in enumerate(groups.values())}
        with self.assertRaises(ValueError):
            m.round32(groups, games, {}, conduct)
        routes = {"ABCDEFGH": dict(zip("ABDEGIKL", "DEFGHABC"))}
        opening = m.round32(groups, games, routes, conduct)
        self.assertEqual(len({t for pair in opening.values() for t in pair}), 32)
        decisions = {}
        for i in range(73, 105):
            pair = opening[i] if i in opening else m.next_match(i, decisions)
            decisions[i] = m.resolve_match(pair, 1, 1, (4, 3))
        self.assertEqual(decisions[103], (decisions[101][1], decisions[102][1]))
        self.assertEqual(decisions[104], (decisions[101][0], decisions[102][0]))

    def test_membership(self):
        members = {k: {"nativo": k != "T3", "team_id_fixture": i}
                   for i, k in enumerate(["T1", "T2", "T3"], 1)}
        self.assertEqual(m.verify_entries(members, "copa_ouro", list(members), {"T2"}), [1, 2, 3])
        for invalid in [["T1", "T1"], ["T2"], ["T3"]]:
            with self.assertRaises(ValueError):
                m.verify_entries(members, "mundial_fifa", invalid, {"T2"})


if __name__ == "__main__":
    unittest.main()
