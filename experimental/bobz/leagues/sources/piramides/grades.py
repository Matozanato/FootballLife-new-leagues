"""Monta as grades da ANFP e LigaPro nas duas receitas da cópia de desenvolvimento."""
import argparse
from collections import Counter
import ctypes
from _ctypes import FreeLibrary
from datetime import date
import json
from pathlib import Path
import tempfile

from auditar import DIR, RECIPE, catalogo, integrar as revisar_bolivia

GRADES = json.loads((DIR / 'grades_2026.json').read_text('utf8'))
LIGAS = {67: ('chile', 16), 338: ('chile', 16), 224: ('equador', 16), 341: ('equador', 12)}
GRADE = 'xline fl26_swiss_brgrid '
DATAS = 'xline fl26_swiss_br_dates '
DESVIOS = 'xline fl26_swiss_br_fixture_days '


def gerar(rid, campo, rodadas, quantidade=None, datas_base=None):
    clubes = set(campo)
    if quantidade is None:
        quantidade = LIGAS[rid][1]
    if len(clubes) != quantidade or len(rodadas) != 2 * (quantidade - 1):
        raise ValueError(f'Campo ou número de rodadas divergente em {rid}')
    pares = set()
    grade = [rid, 0x100 | 0x200 | quantidade, len(rodadas), len(rodadas) * quantidade // 2]
    datas = [rid, len(rodadas)]
    desvios = []
    for rodada, jogos in enumerate(rodadas, 1):
        if Counter(e for _, a, b in jogos for e in (a, b)) != Counter(clubes):
            raise ValueError(f'Inscrição duplicada ou ausente em {rid}, rodada {rodada}')
        dias = [(date.fromisoformat(d) - date(2026, 1, 1)).days for d, _, _ in jogos]
        base = (datas_base or {}).get(rodada, sorted(dias)[len(dias) // 2])
        if not all(0 <= d < 365 for d in dias) or (rodada > 1 and base <= datas[-1]):
            raise ValueError(f'Cronologia divergente em {rid}, rodada {rodada}')
        datas.append(base)
        for dia, (_, mandante, visitante) in zip(dias, jogos):
            if mandante == visitante or (mandante, visitante) in pares:
                raise ValueError(f'Duelo repetido no RID {rid}, rodada {rodada}')
            pares.add((mandante, visitante))
            grade.extend((rodada, mandante, visitante))
            if dia != base:
                desvios.extend((rid, mandante, visitante, base, dia))
    return grade, datas, desvios


def montar(original, campos):
    anterior = revisar_bolivia(original)
    linhas = anterior.decode('utf8').splitlines()
    datas, desvios = [], []
    acrescentar = []
    existentes = {}
    for linha in linhas:
        if linha.startswith(GRADE):
            valores = list(map(int, linha[len(GRADE):].split()))
            if valores[0] in LIGAS:
                if valores[0] in existentes:
                    raise ValueError('Grade duplicada da mesma liga')
                existentes[valores[0]] = valores
    for rid, (pais, _) in LIGAS.items():
        equipes = campos[pais][str(rid)]['clubes']
        grade, calendario, ajustes = gerar(rid, map(int, equipes), GRADES[str(rid)]['rodadas'])
        if rid in existentes and existentes[rid] != grade:
            raise ValueError(f'O RID {rid} já tem outra grade')
        if rid not in existentes:
            acrescentar.append(GRADE + ' '.join(map(str, grade)))
        datas.extend(calendario)
        desvios.extend(ajustes)
    for prefixo, adicional in ((DATAS, datas), (DESVIOS, desvios)):
        lugar = [i for i, linha in enumerate(linhas) if linha.startswith(prefixo)]
        if len(lugar) != 1:
            raise ValueError('Diretiva duplicada ou ausente: ' + prefixo)
        pos = lugar[0]
        atual = list(map(int, linhas[pos][len(prefixo):].split()))
        registros = []
        if prefixo == DATAS:
            i = 0
            while i < len(atual):
                registros.append(atual[i])
                i += 2 + atual[i + 1]
            if i != len(atual):
                raise ValueError('Calendários truncados')
        else:
            if atual[0] != 2026 or (len(atual) - 1) % 5:
                raise ValueError('Registros de remarcação incompatíveis')
            registros = atual[1::5]
        if set(registros) & LIGAS.keys():
            # Outras frentes podem acrescentar diretivas depois desta. Audite cada bloco isoladamente.
            if prefixo == DATAS:
                esperados = {rid: gerar(rid, map(int, campos[p][str(rid)]['clubes']), GRADES[str(rid)]['rodadas'])[1]
                             for rid, (p, _) in LIGAS.items()}
                i = 0
                while i < len(atual):
                    tamanho = 2 + atual[i + 1]
                    if atual[i] in LIGAS and atual[i:i+tamanho] != esperados.pop(atual[i], None):
                        raise ValueError('Calendário preexistente diverge')
                    i += tamanho
                if esperados:
                    raise ValueError('Conjunto de calendários incompleto')
            else:
                retidos = [v for i in range(1, len(atual), 5) if atual[i] in LIGAS for v in atual[i:i+5]]
                if retidos != adicional:
                    raise ValueError('Remarcações preexistentes divergem')
        else:
            linhas[pos] += ' ' + ' '.join(map(str, adicional))
    quebra = '\r\n' if b'\r\n' in original else '\n'
    return (quebra.join(linhas + acrescentar) + quebra).encode('utf8')


def validar_dll(dll, receita):
    lib = ctypes.CDLL(str(dll.resolve()))
    try:
        return validar_registros(lib, receita)
    finally:
        FreeLibrary(lib._handle)


def validar_registros(lib, receita):
    provas = {}
    for prefixo in (GRADE, DATAS, DESVIOS):
        export = prefixo.split()[1]
        registrar = getattr(lib, export)
        registrar.argtypes = (ctypes.POINTER(ctypes.c_uint32), ctypes.c_int)
        quantidade = 0
        for linha in receita.decode('utf8').splitlines():
            if not linha.startswith(prefixo):
                continue
            v = list(map(int, linha[len(prefixo):].split()))
            aceito = registrar((ctypes.c_uint32 * len(v))(*v), len(v))
            if prefixo == GRADE:
                esperado = v[3]
            elif prefixo == DESVIOS:
                esperado = (len(v) - 1) // 5
            else:
                pos, esperado = 0, 0
                while pos < len(v):
                    pos += 2 + v[pos+1]
                    esperado += 1
            if aceito != esperado:
                raise ValueError(f'{export}, {v[0]} retornou {aceito}, esperado {esperado}')
            quantidade += 1 if prefixo == GRADE else aceito
        provas[export] = quantidade
    return provas


def integrar(candidata):
    sider = Path(candidata) / 'SiderAddons'
    mundo = sider / 'livecpk/_FL26Brasil'
    alvos = (mundo / RECIPE, sider / 'modules' / RECIPE)
    original = alvos[0].read_bytes()
    if original != alvos[1].read_bytes():
        raise ValueError('A receita e o espelho já divergiam')
    campos = catalogo(mundo)
    receita = montar(original, campos)
    provas = validar_dll(sider / 'modules/fl26brasil.dll', receita)
    if original != receita:
        gravados = []
        try:
            for alvo in alvos:
                with tempfile.NamedTemporaryFile(dir=alvo.parent, delete=False) as f:
                    try:
                        f.write(receita)
                    finally:
                        temporario = Path(f.name)
                try:
                    temporario.replace(alvo)
                finally:
                    temporario.unlink(missing_ok=True)
                gravados.append(alvo)
        except OSError:
            for alvo in gravados:
                alvo.write_bytes(original)
            raise
    return {'registros_aceitos_na_dll': provas, 'ligas': {
        rid: {'fonte': GRADES[str(rid)]['fonte'], 'participantes': campos[p][str(rid)]['clubes'],
              'rodadas': 2*(n-1), 'partidas': n*(n-1)} for rid, (p, n) in LIGAS.items()}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidata', type=Path)
    args = parser.parse_args()
    print(json.dumps(integrar(args.candidata), indent=2, ensure_ascii=False))
