"""HOM-01-14/HOM-01-13 r10: técnico próprio para cada clube gerado (Team.bin +0x00), na própria geração.

O Modo Editar recusa a Edit data quando dois clubes apontam o mesmo técnico (checagem 0x141ee85f0). Os geradores
que clonam a ficha de um time-modelo (seleções OFI/UFI em selecoes_regionais_banco.py, Copa País em
.work/ordem2-raiz/selecoes-equivalentes/copa-pais-native-01/montar_banco.py) chamam `aplicar_pasta` depois de gravar
o Team.bin: o clube de menor id fica com o técnico; os outros ganham um id novo (acima do maior em uso) e a ficha do
Coach.bin vem do mkcoaches.add_coaches do upstream (mesma lógica do HOM-01-14 r9/tecnicos_proprios.py).
O nome vem de `nome_proprio`: o made_up_name do upstream, sem palavras entre parênteses (os jogadores procedurais
levam o sufixo "(p)", que virava sobrenome: "Favio (p)")."""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '.work', 'modstudio-upstream', 'tools'))
import pesdb  # noqa: E402
import mkcoaches as mk  # noqa: E402


def nome_proprio(pool, country, club):
    """made_up_name do upstream (mesmo hash e mesmas tentativas), pulando nomes com '(' -- assim os nomes que já
    saíam limpos não mudam e só o sufixo de jogador procedural é evitado."""
    if country not in (pool or {}):
        return None
    firsts, lasts, real = pool[country]
    h = (club * 2654435761) & 0xffffffff
    for t in range(8):
        name = "%s %s" % (firsts[(h + 7 * t) % len(firsts)], lasts[(h // 13 + 3 + 5 * t) % len(lasts)])
        if name not in real and '(' not in name:
            return name
    return None


def proprios(T, C, P):
    """T: Team.bin desempacotado (bytearray, alterado no lugar); C, P: Coach/Player desempacotados.
    Devolve (registros novos do Coach.bin, [(clube, técnico antigo, técnico novo)])."""
    u = mk.u32
    por = defaultdict(list)
    for o in range(0, len(T), mk.T_REC):
        por[u(T, o + mk.T_COACH)].append((u(T, o + mk.T_ID), o))
    usados = {u(C, i) for i in range(0, len(C), mk.C_REC)} | set(por)
    prox = max(usados) + 1
    trocas, nomes = [], {}
    pool = mk.name_pool(P)
    for coach, clubes in sorted(por.items()):
        for tid, o in sorted(clubes)[1:]:          # o de menor id (o modelo) fica com o técnico
            T[o + mk.T_COACH:o + mk.T_COACH + 4] = prox.to_bytes(4, 'little')
            nomes[tid] = nome_proprio(pool, mk.club_country(T[o:o + mk.T_REC]), tid)
            trocas.append((tid, coach, prox))
            prox += 1
    add, st = mk.add_coaches(C, bytes(T), names={k: v for k, v in nomes.items() if v}, pool=pool)
    assert st['added'] == len(trocas), (st, len(trocas))
    return add, trocas


def divididos(T):
    por = defaultdict(int)
    for o in range(0, len(T), mk.T_REC):
        por[mk.u32(T, o + mk.T_COACH)] += 1
    return sum(1 for n in por.values() if n > 1)


def aplicar_pasta(pesdb_dir):
    """Reescreve Team.bin e Coach.bin de uma pasta pesdb gerada. Só Team +0x00 dos clubes trocados muda."""
    rd = lambda n: open(os.path.join(pesdb_dir, n), 'rb').read()
    traw, craw = rd('Team.bin'), rd('Coach.bin')
    T0 = pesdb.wesys_unpack(traw)
    T, C = bytearray(T0), pesdb.wesys_unpack(craw)
    add, trocas = proprios(T, C, pesdb.wesys_unpack(rd('Player.bin')))
    dif = [o for o in range(0, len(T), mk.T_REC) if T[o:o + mk.T_REC] != T0[o:o + mk.T_REC]]
    assert len(dif) == len(trocas) and all(T[o + 4:o + mk.T_REC] == T0[o + 4:o + mk.T_REC] for o in dif)
    C2 = C + add
    ids = {mk.u32(C2, i) for i in range(0, len(C2), mk.C_REC)}
    assert divididos(T) == 0 and {mk.u32(T, o) for o in range(0, len(T), mk.T_REC)} <= ids
    if trocas:
        open(os.path.join(pesdb_dir, 'Team.bin'), 'wb').write(pesdb.wesys_pack(bytes(T), traw[:3]))
        open(os.path.join(pesdb_dir, 'Coach.bin'), 'wb').write(pesdb.wesys_pack(C2, craw[:3]))
    return trocas
