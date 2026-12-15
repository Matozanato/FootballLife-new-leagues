"""BobZ96 offline database comparison. Supply your own normalized records."""
import collections
import difflib
import re
import unicodedata

# No shared range is assumed across unrelated projects.
SHARED_ID_MAX = 0


def norm(s):
    s = unicodedata.normalize('NFKD', s.casefold().replace('ø', 'o').replace('đ', 'd').replace('ł', 'l'))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return ' '.join(re.sub(r'\(p\)', ' ', s).replace('.', ' ').replace('-', ' ').replace("'", '').split())


STOP = {'fc', 'cf', 'ec', 'sc', 'ac', 'cd', 'ca', 'club', 'clube', 'de', 'futebol', 'esporte', 'sport', 'cr', 'se', 'afc', 'fk', 'sd', 'us'}
# seleções que os patches gravam em português
PT_EN = {'brasil': 'brazil', 'oma': 'oman', 'tailandia': 'thailand', 'bielorrussia': 'belarus', 'islandia': 'iceland'}


def norm_clube(s):
    t = PT_EN.get(norm(s), norm(s)).split()
    return ' '.join(x for x in t if x not in STOP) or ' '.join(t)


def chaves(j):
    """índices de candidatos: nome completo, tokens ordenados, inicial+sobrenome, nome de camisa"""
    n = j['n']
    t = n.split()
    k = {n, ' '.join(sorted(t))}
    if len(t) > 1:
        k.add(t[0][0] + ' ' + t[-1])
        k.add(t[0] + ' ' + t[-1])
    if j['c']:
        k.add(j['c'])
    return k - {''}


def sim_nome(a, b):
    """0..50"""
    x, y = a['n'], b['n']
    if x == y:
        return 50
    tx, ty = x.split(), y.split()
    if sorted(tx) == sorted(ty):
        return 46
    if len(tx) > 1 and len(ty) > 1:
        if set(tx) <= set(ty) or set(ty) <= set(tx):
            return 38
        if tx[-1] == ty[-1] and tx[0][0] == ty[0][0] and (len(tx[0]) == 1 or len(ty[0]) == 1):
            return 34
    if (a['c'] and a['c'] == y) or (b['c'] and b['c'] == x):
        return 28
    if len(tx) == 1 and tx[0] in ty or len(ty) == 1 and ty[0] in tx:
        return 22
    r = difflib.SequenceMatcher(None, x, y).ratio()
    return int(r * 40) if r >= 0.82 else 0


def partilha(a, b):
    return any(len(t) >= 4 for t in set(a['n'].split()) & set(b['n'].split()))


def mesma_ficha(a, b):
    return a['nac'] == b['nac'] and abs(a['idade'] - b['idade']) <= 1 and abs(a['alt'] - b['alt']) <= 2 and a['pos'] == b['pos']


def pontuar(a, b, mesmo_clube, tem_xara=False):
    nome = sim_nome(a, b)
    if mesmo_clube and not tem_xara and partilha(a, b) and (a['id'] == b['id'] or mesma_ficha(a, b)):
        nome = max(nome, 22)
    if not nome:
        return 0, 0
    s = nome
    s += 20 if a['nac'] == b['nac'] else -15
    di = abs(a['idade'] - b['idade'])
    s += {0: 15, 1: 11, 2: 4, 3: -4}.get(di, -22)
    dh = abs(a['alt'] - b['alt'])
    s += 8 if dh <= 2 else 3 if dh <= 5 else -8 if dh > 10 else 0
    s += 5 if a['pos'] == b['pos'] else 0
    s += 22 if mesmo_clube else 0
    if a['id'] == b['id'] and (a['id'] <= SHARED_ID_MAX or a['nac'] == b['nac']):  # mesmo ID, já com nome parecido
        s += 20
    return s, nome


def casar_jogadores(ext, alvo, mesmo_clube):
    """1:1 guloso por pontuação. Devolve {id_ext: (id_alvo, pontos, 'C' confirmado | 'I' incerto)}"""
    idx = collections.defaultdict(list)
    for j in alvo.values():
        if j['n'] and not j.get('proc'):
            for k in chaves(j):
                idx[k].append(j['id'])
    pares, melhores = [], collections.defaultdict(list)
    for a in ext.values():
        if not a['n']:
            continue
        cand = set()
        for k in chaves(a):
            if len(idx.get(k, ())) <= 400:
                cand.update(idx.get(k, ()))
        cand.update(i for i in mesmo_clube.get(a['id'], ()) if i in alvo and not alvo[i].get('proc'))
        xara = ' ' in a['n'] and any(alvo[i]['n'] == a['n'] for i in idx.get(a['n'], ()))
        for i in cand:
            s, nome = pontuar(a, alvo[i], i in mesmo_clube.get(a['id'], ()), xara)
            if s >= 60:
                pares.append((s, nome, a['id'], i))
                melhores[a['id']].append(s)
    # 1º dentro do próprio clube (nome compatível, mesma nacionalidade, idade próxima); só o resto vai para a busca geral
    def em_casa(a, i, nome):
        return (nome >= 22 and i in mesmo_clube.get(a, ()) and ext[a]['nac'] == alvo[i]['nac']
                and abs(ext[a]['idade'] - alvo[i]['idade']) <= 2)

    casa = collections.Counter(a for _, nome, a, i in pares if em_casa(a, i, nome))
    out, usado = {}, set()
    for s, nome, a, i in sorted(pares, key=lambda p: (not em_casa(p[2], p[3], p[1]), -p[0], -p[1], p[2], p[3])):
        if a in out or i in usado:
            continue
        rival = sorted(melhores[a], reverse=True)[1:2]
        # homônimos: nome de uma palavra só vale como certo apenas dentro do mesmo clube
        junto = i in mesmo_clube.get(a, ())
        curto = ' ' not in ext[a]['n'] or ' ' not in alvo[i]['n']
        certo = s >= 85 and (nome >= 28 and (junto or not curto) or junto and mesma_ficha(ext[a], alvo[i])) and (not rival or s - rival[0] >= 8)
        # único compatível no clube e ficha próxima: não depende de rivais de fora
        if em_casa(a, i, nome) and casa[a] == 1:
            certo = certo or abs(ext[a]['idade'] - alvo[i]['idade']) <= 1 and abs(ext[a]['alt'] - alvo[i]['alt']) <= 5
        out[a] = (i, s, 'C' if certo else 'I')
        usado.add(i)
    return out


def casar_clubes(ext, ext_jog, alvo, alvo_jog):
    """casa pelo nome e pelo elenco em comum. {id_ext: (id_alvo, 'C'|'I', em_comum)}"""
    por_nome, por_jog = collections.defaultdict(set), collections.defaultdict(set)
    for t, c in alvo.items():
        por_nome[norm_clube(c['nome'])].add(t)
        for p, _ in c['elenco']:
            j = alvo_jog.get(p)
            if j and j['n'] and not j.get('proc'):
                por_jog[j['n']].add(t)
    pares = []
    for t, c in ext.items():
        nomes = {ext_jog[p]['n'] for p, _ in c['elenco'] if p in ext_jog and ext_jog[p]['n']}
        comum = collections.Counter(x for n in nomes if len(por_jog.get(n, ())) <= 12 for x in por_jog.get(n, ()))
        nc = norm_clube(c['nome'])
        cand = set(por_nome.get(nc, ())) | {x for x, k in comum.most_common(8) if k >= 4}
        if t in alvo:
            cand.add(t)
        for x in cand:
            k = comum[x]
            igual = norm_clube(alvo[x]['nome']) == nc
            frac = k / max(len(nomes), 1)
            mesmo_id = x == t
            if igual and (k >= 4 or mesmo_id) or k >= 8 and frac >= 0.4:
                q = 'C'
            elif igual or k >= 6 and frac >= 0.25:
                q = 'I'
            else:
                continue
            pares.append((q == 'C', k + 6 * igual + 3 * mesmo_id, t, x, q, k))
    out, usado = {}, set()
    for _, _, t, x, q, k in sorted(pares, key=lambda p: (not p[0], -p[1], p[2], p[3])):
        if t not in out and x not in usado:
            out[t] = (x, q, k)
            usado.add(x)
    # 2ª passada, só para os que sobraram: grafia parecida e candidato único (sempre 'incerto')
    livres = [(x, norm_clube(c['nome'])) for x, c in alvo.items() if x not in usado]
    for t, c in ext.items():
        if t in out:
            continue
        nc = norm_clube(c['nome'])
        tk = set(nc.split())
        cand = [x for x, n in livres if x not in usado and (difflib.SequenceMatcher(None, nc, n).ratio() >= 0.88
                or len(tk) >= 2 and tk <= set(n.split()) or len(set(n.split())) >= 2 and set(n.split()) <= tk)]
        if len(cand) == 1:
            out[t] = (cand[0], 'I', 0)
            usado.add(cand[0])
    return out
