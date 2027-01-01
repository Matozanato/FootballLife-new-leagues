"""Guarde um fechamento apurado por carreira, conteúdo do save, edição e competição."""
import hashlib
import json
from pathlib import Path
import sqlite3
from uuid import UUID


def chave(carreira, save, ano, competicao):
    if not competicao or type(ano) is not int or not 1900 <= ano <= 3000:
        raise ValueError("Competição ou edição inválida")
    with Path(save).open("rb") as arquivo:
        if not arquivo.peek(1):
            raise ValueError("Save vazio")
        digest = hashlib.file_digest(arquivo, "sha256").hexdigest()
    return str(UUID(str(carreira))), digest, ano, competicao


def registrar(banco, carreira, save, ano, competicao, apuracao):
    k = chave(carreira, save, ano, competicao)
    dado = json.dumps(apuracao, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    db = sqlite3.connect(banco)
    try:
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS fechamento
                       (carreira TEXT, save TEXT, ano INTEGER, competicao TEXT, dados TEXT NOT NULL,
                        PRIMARY KEY (carreira,save,ano,competicao))""")
            db.execute("INSERT OR IGNORE INTO fechamento VALUES (?,?,?,?,?)", (*k, dado))
            atual, = db.execute("SELECT dados FROM fechamento WHERE (carreira,save,ano,competicao)=(?,?,?,?)", k).fetchone()
            if atual != dado:
                raise ValueError("Resultados diferentes para o mesmo fechamento")
    finally:
        db.close()


def recuperar(banco, carreira, save, ano, competicao):
    k = chave(carreira, save, ano, competicao)
    db = sqlite3.connect(Path(banco).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        linha = db.execute("SELECT dados FROM fechamento WHERE (carreira,save,ano,competicao)=(?,?,?,?)", k).fetchone()
        return json.loads(linha[0]) if linha else None
    finally:
        db.close()
