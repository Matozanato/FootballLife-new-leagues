"""python tools/test_lang_no_lost_letters.py

No translation has a letter lost to "?" (01.12.2026: the Remove leagues review of 3410f9ce had
about 60 strings in es/fr/pt/hr with each accented letter written as "?", "Trofeji ni?ih liga",
"D?tails de la suppression", and the review's lines "Liga 2 ? Liga 1"). A "?" between two letters
is never right in these languages; French puts a space before its "?".
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    bad_re = re.compile(r"[^\W\d_]\?[^\W\d_]")
    for lang in ("es", "fr", "pt", "hr"):
        for d in ("modstudio/lang", "lang"):
            p = os.path.join(HERE, d, lang + ".json")
            if not os.path.exists(p):
                continue
            data = json.load(open(p, encoding="utf-8"))
            vals = data.values() if isinstance(data, dict) else []
            bad = [v for v in vals if isinstance(v, str) and bad_re.search(v)]
            ok("%s/%s.json: no letter lost to '?' (%s)" % (d, lang, bad[:3]), not bad)
    for f, s in (("modstudio/pages/builder.py", 'f"{name} ? {label}"'),
                 ("modstudio/pages/leagues.py", '"  ? " + label')):
        ok("%s: the Remove review's line has no lost character" % f,
           s not in open(os.path.join(HERE, f), encoding="utf-8").read())
    print("all passed")


if __name__ == "__main__":
    main()
