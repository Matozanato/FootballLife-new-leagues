"""Exercita quatro zonas de 16 do Interior em um CID e em dois campos alternativos."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import struct
import subprocess
import sys

from abertura_argentina import conferir
from capacidade import PROJECT, check, index, table_dir, u32
from expandir import cid
from interior_2027 import ZONAS

sys.path.insert(0, str(PROJECT / 'expansao/piramides'))
from pacena import ZIG, empacotar
from test_campos_seriados import testar
from promocional_virada import grade_circular
sys.path.insert(0, str(PROJECT / 'expansao/capacidade'))

CID = 845
RIDS = (63010, 63011, 63012, 63013)
CHAVE = 64130
NOME = 'Torneo Argentino del Interior'


def apurar(zonas, regioes, alternativa):
    tabelas = []
    descem = []
    for zona, par in zip(zonas, ZONAS, strict=True):
        for r in par:
            check(sum(regioes[t] == r for t in zona) == 8, 'Cada região deve ter oito clubes')
        ordem = sorted(zona, reverse=alternativa)
        for r in par:
            descem.extend([t for t in ordem if regioes[t] == r][-2:])
        tabelas.append(ordem)
    # A semente projetada prefere a mesma posição em cada zona. O boletim definirá o sorteio.
    sementes = [t[r] for r in range(4) for t in tabelas]
    oitavas = list(zip(sementes[:8], reversed(sementes[8:]), strict=True))
    vencedores = [j[int(alternativa)] for j in oitavas]
    quartas = list(zip(vencedores[:4], reversed(vencedores[4:]), strict=True))
    subir = [j[int(alternativa)] for j in quartas]
    rep = [j[not alternativa] for j in quartas]
    repescagem = [(rep[0],rep[3]),(rep[1],rep[2])]
    subir.extend(j[int(alternativa)] for j in repescagem)
    check(len(set(subir)) == 6 and len(set(descem)) == 16 and not set(subir)&set(descem),
          'As seis vagas e os 16 descensos precisam ser disjuntos')
    return {'classificados': sementes, 'oitavas': oitavas, 'quartas': quartas, 'repescagem': repescagem,
            'sobem_federal': subir, 'descem_regional': descem}


def montar(db, saida, zonas, editor):
    nomes = ('Competition', 'CompetitionRegulation', 'CompetitionEntry')
    paths = [db / (n + '.bin') for n in nomes]
    comps, regs, entradas = [index(p, n) for p, n in zip(paths, nomes, strict=True)]
    check(CID not in comps and not set((*RIDS,CHAVE)) & regs.keys(), 'Faixa do Interior ocupada')
    ids = [t for zona in zonas for t in zona]
    check(len(ids) == len(set(ids)) == 64 and set(ids) <= index(db/'Team.bin', 'Team').keys(),
          'O campo precisa conter 64 clubes cadastrados')
    novo = bytearray(comps[825]); novo[5], novo[7] = CID & 255, CID >> 8
    codigo = b'ARGENTINA_INTERIOR'
    check(len(codigo) < len(novo)-8, 'Código do Interior excede o registro')
    novo[8:] = codigo.ljust(len(novo)-8, b'\0')
    comps[CID] = bytes(novo)
    for num, rid in enumerate(RIDS, 1):
        row = bytearray(regs[33792])
        editor.put_names(row, 0, f'{NOME} - Zona {num}')
        row[:8] = struct.pack('<4H', 0, rid, 0, 0)
        row[8], row[2320] = CID & 255, CID >> 8
        row[11] = (row[11] & 192) | 16
        regs[rid] = bytes(row)
    row = bytearray(regs[64128])
    editor.put_names(row, 0, f'{NOME} - Eliminatorias')
    row[:8] = struct.pack('<4H', 0, CHAVE, 0, 0)
    row[8], row[2320] = CID & 255, CID >> 8
    row[11] = (row[11] & 192) | 16
    regs[CHAVE] = bytes(row)
    modelo = next(r for r in entradas.values() if cid(r, 8, 11) == 825)
    base = max(entradas)
    for i, time in enumerate(ids, 1):
        row = bytearray(modelo); row[8], row[9], row[11] = CID & 255, i, CID >> 8
        struct.pack_into('<II', row, 0, time, base+i)
        entradas[base+i] = bytes(row)
    destino = table_dir(saida)
    destino.mkdir(parents=True)
    for p, nome, tabela in zip(paths, nomes, (comps, regs, entradas), strict=True):
        novo = destino / p.name
        novo.write_bytes(empacotar(p, [tabela[k] for k in sorted(tabela)]))
        lido = index(novo, nome)
        old = index(p, nome)
        check(bytes(editor.load(destino, p.name)) == b''.join(lido.values()) and
              all(lido[k] == v for k,v in old.items()), f'Releitura ou preservação falhou em {nome}')
    campo = [u32(r,0) for r in entradas.values() if cid(r,8,11) == CID]
    check(campo == ids, 'Campo lido pelo editor divergiu das quatro zonas')
    return sorted(regs)


def testar_interior(candidata, fonte, join, pasta, executavel):
    from editor_modules import EditorModules
    loader = EditorModules(candidata / 'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0, loader)
    try:
        import mkleague
        dados = conferir(candidata, PROJECT/'.work/ordem2-raiz/regional/ensaio-02')
        sider = candidata / 'SiderAddons'
        db = table_dir(sider / 'livecpk/_FL26Brasil')
        pasta.mkdir()
        exe = pasta / 'mandos.exe'
        subprocess.run([ZIG, 'cc', '-O2', '-I', fonte, PROJECT/'expansao/ordem2/prova_peru.c',
                        '-o', exe], check=True)
        evidencias = []
        for i, cenario in enumerate(dados['cenarios'], 1):
            zonas = cenario['zonas_projetadas_interior']
            palco = pasta / f'cenario-{i}'
            regs = montar(db, palco, zonas, mkleague)
            blocos = [[CID, 2027, rid, 1+16*j, 16, 64] for j,rid in enumerate(RIDS)]
            vetores = testar(join, palco, blocos, sider/'modules/brasil_config.lua')
            check([v[6:] for v in vetores] == zonas, 'O leitor Lua inverteu as zonas')
            mandos = []
            for rid, zona in zip(RIDS, zonas, strict=True):
                v = grade_circular(rid, zona)
                prova = subprocess.check_output([exe, str(rid)], input=' '.join(map(str,v)), text=True, encoding='utf8')
                mandos.append(prova.strip())
            metro = grade_circular(335, cenario['campos']['primera_b'])
            check(metro[2:4] == [46,506], 'A B Metropolitana não obteve 46 datas e 506 partidas')
            prova = subprocess.check_output([exe, '335'], input=' '.join(map(str,metro)), text=True, encoding='utf8')
            fases = apurar(zonas, cenario['regioes_projetadas_interior'], i == 2)
            evidencias.append({'blocos': blocos, 'mandos': mandos, 'mandos_primera_b': prova.strip(),
                               'apuracao_projetada': fases})
        sys.path.insert(0, str(PROJECT/'.work/exp-capacidade-rid/python'))
        from test_busca_regulamentos import ensaiar
        with redirect_stdout(StringIO()) as log:
            ensaiar(executavel, candidata, regs)
        dados['bancada_interior'] = {'cid': CID, 'rids': RIDS, 'rid_eliminatorias': CHAVE, 'cenarios': evidencias,
                                   'leitor_fl27': log.getvalue().strip(), 'regulamentos_compostos': len(regs),
                                   'jogos_por_cenario': 960, 'rodadas_por_zona': 30,
                                   'referencia_projecao_fases': 'https://github.com/Matozanato/FootballLife-new-leagues/pull/171',
                                   'alcance': 'Reserva de bancada e rodízio de referência. O regulamento da edição define a grade.'}
        (pasta/'abertura-argentina-2027.json').write_text(json.dumps(dados,ensure_ascii=False,indent=2)+'\n','utf8')
    finally:
        sys.meta_path.remove(loader)
    return len(regs)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata', 'fonte', 'join', 'pasta', 'executavel'):
        p.add_argument(nome, type=Path)
    a = p.parse_args()
    saida = a.pasta.resolve()
    check(saida.is_relative_to(PROJECT/'.work') and not saida.exists(), 'Use uma bancada nova em E:')
    r = testar_interior(a.candidata.resolve(strict=True), a.fonte.resolve(strict=True),
                        a.join.resolve(strict=True), saida, a.executavel.resolve(strict=True))
    print(f'Dois cenários: 960 jogos no Interior e 506 na B. Leitor FL27: {r} regulamentos.')
