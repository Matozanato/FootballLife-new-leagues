"""Audit calendar occupancy and possible club versus international conflicts."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
import json
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "capacity"))
from formato import load
from records import u32


def medir(snapshot, db, catalog, fixtures):
    teams=load(db/"Team.bin")
    known={u32(r,8) for r in teams}
    agenda, occupied, jornadas = {},defaultdict(set),Counter()
    ignoradas = 0
    for rid, edicoes in snapshot.items():
        for edicao, campo in edicoes.items():
            for j in campo["confrontos"]:
                a,b,d = j.get("mandante"),j.get("visitante"),j.get("data")
                if not all(type(t) is int and t in known for t in (a,b)) or not d:
                    ignoradas += 1
                    continue
                d = date.fromisoformat(d).isoformat()
                # Keep the full calendar index to distinguish equal low words.
                ident = j["indice_no_calendario"]
                key=(edicao,ident)
                item=(d,a,b)
                if key in agenda:
                    if agenda[key]!=item:
                        raise ValueError(f"Conflicting fixture at calendar index: {key}")
                    continue
                agenda[key]=item
                for t in (a,b):
                    occupied[d,t].add((edicao,rid,ident))
                jornadas[d]+=1
    colis = [{"data":d,"team_id":t,"jogos":sorted(g)} for (d,t),g in sorted(occupied.items()) if len(g)>1]
    with catalog.open(encoding="utf-8-sig",newline="") as f:
        ids = {}
        for row in csv.DictReader(f, delimiter=";"):
            code = row["codigo_fifa"]
            if not code or code in ids:
                raise ValueError("Missing or repeated association code")
            ids[code] = int(row["team_ids"])
    nacional={u32(r,8) for r in teams if r[83]&128}
    if not set(ids.values()) <= nacional:
        raise ValueError("Association must identify a national team")
    clubes, convocados = defaultdict(set),defaultdict(set)
    for r in load(db/"PlayerAssignment.bin"):
        p,t=u32(r,4),u32(r,8)
        if t in nacional:
            convocados[t].add(p)
        else:
            clubes[p].add(t)
    internacionais = set()
    for day, home, away in fixtures:
        if home not in ids or away not in ids:
            raise ValueError("Unknown association")
        internacionais.add((date.fromisoformat(day).isoformat(), home, away))
    risco = set()
    for d,a,b in internacionais:
        for sigla in (a,b):
            for p in convocados[ids[sigla]]:
                for clube in clubes[p]:
                    if (d,clube) in occupied:
                        risco.add((d,sigla,p,clube))
    return {"partidas_unicas_com_times":len(agenda),"linhas_sem_participantes_ou_data":ignoradas,
            "pico_observado":max(jornadas.values(),default=0),"colisoes_mesmo_time_e_data":colis,
            "partidas_internacionais_projetadas":len(internacionais),
            "possiveis_conflitos_clube_selecao":sorted(risco)}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkpoint",type=Path)
    p.add_argument("pesdb",type=Path)
    p.add_argument("associacoes",type=Path)
    p.add_argument("fixtures",type=Path)
    args=p.parse_args()
    print(json.dumps(medir(json.loads(args.checkpoint.read_bytes()),args.pesdb,args.associacoes,
                           json.loads(args.fixtures.read_bytes())),ensure_ascii=False,indent=2))
