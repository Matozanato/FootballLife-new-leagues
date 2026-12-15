"""Classificação dos mundiais em bancada, a partir de resultados continentais por carreira."""
from collections import Counter, defaultdict
import hashlib
from itertools import combinations
import json
import os
from pathlib import Path
import random
import sqlite3
import tempfile
from uuid import UUID


VAGAS_2025 = {"UEFA": 12, "CONMEBOL": 6, "AFC": 4, "CAF": 4, "CONCACAF": 4, "OFC": 1}


def temporada(db, ano, conf, campeao, classificacao):
    """Substitui atomicamente a edição recalculada após uma recarga da mesma carreira."""
    if conf not in VAGAS_2025 or campeao not in classificacao:
        raise ValueError("Falta a classificação do campeão continental")
    if any(type(t) is not int or t <= 0 or type(p) is not int or p < 0 for t, p in classificacao.items()):
        raise ValueError("ID ou pontos continentais inválidos")
    with db:
        db.execute("DELETE FROM ranking WHERE ano=? AND conf=?", (ano, conf))
        db.execute("INSERT OR REPLACE INTO campeoes VALUES (?, ?, ?)", (ano, conf, campeao))
        db.executemany("INSERT INTO ranking VALUES (?, ?, ?, ?)",
                       ((ano, conf, t, p) for t, p in classificacao.items()))


def abrir(pasta, carreira):
    """Cada linhagem de save tem um identificador próprio. Bifurcações recebem outro UUID."""
    path = Path(pasta) / (str(UUID(carreira)) + ".sqlite")
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS campeoes(ano INTEGER, conf TEXT, clube INTEGER NOT NULL,
                                            PRIMARY KEY(ano, conf));
        CREATE TABLE IF NOT EXISTS ranking(ano INTEGER, conf TEXT, clube INTEGER, pontos INTEGER NOT NULL,
                                           PRIMARY KEY(ano, conf, clube));
        CREATE TABLE IF NOT EXISTS torneios(ano INTEGER, nome TEXT, jogos TEXT NOT NULL,
                                            PRIMARY KEY(ano, nome));
        CREATE TABLE IF NOT EXISTS carreira(id INTEGER PRIMARY KEY CHECK(id=1), uuid TEXT NOT NULL);
    """)
    with db:
        db.execute("INSERT OR IGNORE INTO carreira VALUES(1,?)", (str(UUID(carreira)),))
    if db.execute("SELECT uuid FROM carreira").fetchone()[0] != str(UUID(carreira)):
        db.close()
        raise ValueError("Arquivo associado a outra carreira")
    return db


def copia_save(db, pasta, carreira, arquivo_save, restaurar=False):
    """O slot pode ser reutilizado. Vincula o estado a seus bytes e à linhagem da carreira."""
    if db.execute("SELECT uuid FROM carreira").fetchone()[0] != str(UUID(carreira)):
        raise ValueError("Estado de outra carreira")
    with Path(arquivo_save).open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    folder = Path(pasta).resolve() / str(UUID(carreira))
    folder.mkdir(exist_ok=True)
    path = folder / (digest + ".sqlite")
    if restaurar:
        if not path.is_file():
            raise FileNotFoundError(path)
        source = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        try:
            if source.execute("SELECT uuid FROM carreira").fetchone()[0] != str(UUID(carreira)):
                raise ValueError("Snapshot de outra carreira")
            source.backup(db)
        finally:
            source.close()
    else:
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            temporary = Path(tmp) / "estado.sqlite"
            snap = sqlite3.connect(temporary)
            try:
                db.backup(snap)
            finally:
                snap.close()
            os.replace(temporary, path)
    return path


def registrar_edicao(db, ano, nome, jogos):
    with db:
        db.execute("INSERT OR REPLACE INTO torneios VALUES (?,?,?)", (ano, nome, json.dumps(jogos)))


def pontos(conf, vitorias, empates, fases, *, oitavas=False):
    """Ranking de acesso da edição 2025. Fases inclui a entrada na fase de grupos."""
    if conf not in VAGAS_2025 or min(vitorias, empates, fases) < 0 or (oitavas and fases < 2):
        raise ValueError("Resultado continental inválido")
    if conf == "UEFA":
        return 2*vitorias + empates + (4 if fases else 0) + (5 if oitavas else 0) + max(0, fases-2)
    return 3*vitorias + empates + 3*fases


def participantes(db, fim, sede, associacoes, desempates, vagas=None):
    """Quatro anos completos; o desempate de ranking e a vaga-sede vêm da edição."""
    vagas = VAGAS_2025 if vagas is None else vagas
    if set(vagas) != set(VAGAS_2025) or sum(vagas.values()) != 31 or sede not in associacoes:
        raise ValueError("Distribuição de vagas ou clube-sede inválidos")
    campo = []
    for conf, limite in vagas.items():
        campeoes = db.execute("SELECT clube FROM campeoes WHERE conf=? AND ano BETWEEN ? AND ? ORDER BY ano",
                              (conf, fim-3, fim)).fetchall()
        if len(campeoes) != 4:
            raise ValueError(f"{conf}: faltam edições continentais no ciclo")
        titulos = list(dict.fromkeys(t[0] for t in campeoes))
        pontos_ciclo = dict(db.execute("SELECT clube,SUM(pontos) FROM ranking WHERE conf=? AND ano BETWEEN ? AND ? GROUP BY clube",
                                       (conf, fim-3, fim)))
        if conf == "OFC":
            pontos_ciclo = {t: pontos_ciclo[t] for t in titulos}
            locais = []
        else:
            locais = list(titulos)
        if len(locais) > limite:
            raise ValueError(f"{conf}: títulos ultrapassam as vagas desta edição")
        contagem = Counter(associacoes[t] for t in locais)
        for score in sorted(set(pontos_ciclo.values()), reverse=True):
            if len(locais) == limite:
                break
            iguais = [t for t, p in pontos_ciclo.items() if p == score and t not in locais
                      and contagem[associacoes[t]] < 2]
            if len(iguais) > 1 and (len(locais) + len(iguais) > limite or
                                    any(contagem[f] + n > 2 for f, n in Counter(associacoes[t] for t in iguais).items())):
                if not all(t in desempates for t in iguais) or len({desempates[t] for t in iguais}) != len(iguais):
                    raise ValueError(f"{conf}: falta o desempate oficial entre {iguais}")
                iguais.sort(key=desempates.__getitem__)
            for t in iguais:
                if len(locais) < limite and contagem[associacoes[t]] < 2:
                    locais.append(t)
                    contagem[associacoes[t]] += 1
        if len(locais) != limite:
            raise ValueError(f"{conf}: mérito esportivo insuficiente para {limite} vagas")
        campo.extend(locais)
    if len(set([*campo, sede])) != 32:
        raise ValueError("A vaga do anfitrião ou um clube continental está duplicado")
    return [*campo, sede]


def sorteio(potes, conf, associacoes, seed, permitidos=None):
    """Sorteia quatro potes; permitidos restringe cada clube aos grupos previstos pela edição."""
    if len(potes) != 4 or any(len(p) != 8 for p in potes) or len(set(sum((list(p) for p in potes), []))) != 32:
        raise ValueError("Esperados quatro potes distintos de oito clubes")
    clubes = [t for p in potes for t in p]
    if any(t not in conf or t not in associacoes for t in clubes):
        raise ValueError("Clube sem confederação ou associação")
    if any(n > 8 for n in Counter(associacoes[t] for t in clubes).values()) or any(
        n > (16 if c == "UEFA" else 8) for c,n in Counter(conf[t] for t in clubes).items()
    ):
        raise ValueError("Não há grupos suficientes para separar estes participantes")
    rng = random.Random(seed)
    grupos = [[] for _ in range(8)]
    def distribuir(p, restantes):
        if not restantes:
            return p == 3 or distribuir(p+1, list(potes[p+1]))
        escolhas = {}
        for t in restantes:
            escolhas[t] = [i for i, g in enumerate(grupos) if len(g) == p and
                           i in (permitidos or {}).get(t, range(8)) and
                           all(associacoes[u] != associacoes[t] for u in g) and
                           sum(conf[u] == conf[t] for u in g) < (2 if conf[t] == "UEFA" else 1)]
        t = min(restantes, key=lambda t: len(escolhas[t]))
        rng.shuffle(escolhas[t])
        for i in escolhas[t]:
            grupos[i].append(t)
            if distribuir(p, [u for u in restantes if u != t]):
                return True
            grupos[i].pop()
        return False
    if not distribuir(0, list(potes[0])):
        raise ValueError("Sorteio incompatível com os potes e restrições da edição")
    return grupos


def classificar(grupo, resultados, conduta, sorte):
    esperados = {frozenset(p) for p in combinations(grupo, 2)}
    recebidos = {frozenset((a,b)) for a,b,x,y in resultados}
    if len(grupo) != 4 or len(esperados) != 6 or recebidos != esperados or len(resultados) != 6:
        raise ValueError("Grupo incompleto")
    def apurar(ids):
        tabela = {t: [0, 0, 0] for t in ids}
        for a,b,x,y in resultados:
            if min(x,y) < 0:
                raise ValueError("Placar inválido")
            if a not in tabela or b not in tabela:
                continue
            for t,gc,gs in [(a,x,y),(b,y,x)]:
                tabela[t][0] += 3 if gc > gs else int(gc == gs)
                tabela[t][1] += gc-gs
                tabela[t][2] += gc
        return tabela
    geral = apurar(grupo)
    def separar(times, chave):
        blocos = defaultdict(list)
        for t in times:
            blocos[chave(t)].append(t)
        return [blocos[k] for k in sorted(blocos, reverse=True)]
    def direto(times):
        if len(times) == 1:
            return times
        parcial = apurar(times)
        blocos = separar(times, lambda t: tuple(parcial[t]))
        if len(blocos) > 1:
            return [t for b in blocos for t in direto(b)]
        ordem = []
        for bloco in separar(times, lambda t: (geral[t][1], geral[t][2], conduta[t])):
            if len(bloco) > 1:
                if any(t not in sorte for t in bloco) or len({sorte[t] for t in bloco}) != len(bloco):
                    raise ValueError("Falta o sorteio de desempate")
                bloco.sort(key=sorte.__getitem__)
            ordem.extend(bloco)
        return ordem
    return [t for b in separar(grupo, lambda t: geral[t][0]) for t in direto(b)]


def intercontinental(db, ano, decidir):
    """Cinco jogos anuais. O callback devolve o vencedor do confronto, incluindo pênaltis."""
    times = dict(db.execute("SELECT conf,clube FROM campeoes WHERE ano=?", (ano,)))
    if set(times) != set(VAGAS_2025) or len(set(times.values())) != 6:
        raise ValueError("São necessários os seis representantes da edição")
    jogos = []
    def jogar(fase, a, b):
        vencedor = decidir(fase, a, b)
        if vencedor not in (a,b):
            raise ValueError("Vencedor alheio ao confronto")
        jogos.append((fase, a, b, vencedor))
        return vencedor
    inicial, seguinte = ("AFC", "CAF") if ano % 2 == 0 else ("CAF", "AFC")
    preliminar = jogar("play-off", times[inicial], times["OFC"])
    africa_asia_pacifico = jogar("África–Ásia–Pacífico", times[seguinte], preliminar)
    americas = jogar("Dérbi das Américas", times["CONMEBOL"], times["CONCACAF"])
    desafiante = jogar("Challenger Cup", americas, africa_asia_pacifico)
    jogar("final", times["UEFA"], desafiante)
    registrar_edicao(db, ano, "Intercontinental", jogos)
    return jogos


def mundial(db, ano, grupos, placar, decidir, conduta, sorte, primeiro=2029):
    """Tabela de 63 jogos. Grupos e chaves usam posições, nunca nomes fixos."""
    if ano < primeiro or (ano-primeiro) % 4:
        raise ValueError("Ano fora do ciclo quadrienal")
    if len(grupos) != 8 or any(len(g) != 4 for g in grupos) or len({t for g in grupos for t in g}) != 32:
        raise ValueError("São necessários oito grupos de quatro clubes")
    jogos, ordem = [], []
    for i, grupo in enumerate(grupos):
        resultados = []
        for a,b in combinations(grupo, 2):
            x,y = placar(i, a, b)
            resultados.append((a,b,x,y))
            jogos.append((f"grupo {chr(65+i)}",a,b,x,y))
        ordem.append(classificar(grupo, resultados, conduta, sorte))
    vencedores = {}
    def jogar(numero, a, b):
        vencedor = decidir(numero, a, b)
        if vencedor not in (a,b):
            raise ValueError("Vencedor alheio ao confronto")
        vencedores[numero] = vencedor
        jogos.append((numero, a, b, vencedor))
    oitavas = [(0,1), (2,3), (1,0), (3,2), (4,5), (6,7), (7,6), (5,4)]
    for n,(a,b) in enumerate(oitavas, 49):
        jogar(n, ordem[a][0], ordem[b][1])
    for n,(a,b) in enumerate(((53,54),(49,50),(51,52),(55,56),(57,58),(59,60),(61,62)),57):
        jogar(n, vencedores[a], vencedores[b])
    registrar_edicao(db, ano, "Mundial de Clubes", jogos)
    return jogos
