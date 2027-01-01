"""Prepara e relê a inscrição física de seleções regionais OFI/UFI em bancada."""
import argparse
from ctypes import POINTER, WinDLL, c_int, c_uint32
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, cid, index, table_dir, validate
from bezinha.montar import bits, fixed
from expandir import COUNTS, SELECOES_REGIONAIS
import tecnicos

sys.path.insert(0, str(PROJECT/'expansao/piramides'))
from pacena import empacotar
from test_campos_seriados import testar

TRABALHO = PROJECT/'.work/ordem2-raiz'
TABELAS = ('Team', 'Competition', 'CompetitionRegulation', 'CompetitionEntry')


def competicoes(work):
    ofi = json.loads((work/'selecoes-ofi/ofi-candidata-setores.json').read_text('utf8'))
    ufi = json.loads((work/'selecoes-ufi/clubes-ufi-candidata.json').read_text('utf8'))
    interligas = json.loads(Path(__file__).with_name('interligas_2026.json').read_text('utf8'))
    setores = [(f'{regiao.capitalize()} · Serie {serie}', nomes)
               for regiao, series in ofi['series'].items() for serie, nomes in series.items()]
    ligas = [nome for _, a, b, *_ in interligas['series'] for nome in (a, b)]
    fontes = (ofi['fontes'], interligas['fontes'])
    filiadas = ({nome: [r['team_id'] for r in ofi['clubes'] if r['setor'] == nome]
                 for _, nomes in setores for nome in nomes},
                {nome: [r['team_id'] for r in ufi['clubes_com_filiacao_documentada'] if r['nome_na_chave'] == nome]
                 for nome in ligas})
    campos = (setores, [('Fase interdepartamental', ligas)])
    projecoes = ('Séries absolutas de referência de 2026. A edição futura depende de novo boletim da OFI.',
                 'Primeira fase nacional de referência 2026/27. Duas vagas e os confrontos seguintes aguardam boletim.')
    resultado = {}
    for entidade, comp, base, grupos, provas, afiliacoes, projecao in zip(
            ('ofi', 'ufi'), (878, 879), (80200, 80235), campos, fontes, filiadas, projecoes, strict=True):
        formatos = SELECOES_REGIONAIS[comp]
        rids = list(formatos)
        nomes = [nome for _, nomes in grupos for nome in nomes]
        check(len(set(nomes)) == len(nomes) == sum(n for _, n in list(formatos.values())[:-1]),
              f'{entidade}: campo incompleto ou repetido')
        teams = {nome: base+i for i, nome in enumerate(nomes)}
        cortes = []
        inscricoes = []
        posicao = 1
        for rid, (rotulo, nomes) in zip(rids[:-1], grupos, strict=True):
            ids = [teams[nome] for nome in nomes]
            check(len(ids) == formatos[rid][1], f'{entidade}: dimensão do campo {rid} divergente')
            inscricoes.append({'rid': rid, 'name': rotulo, 'teams': ids})
            cortes.append([comp, 2026, rid, posicao, len(ids), len(teams)])
            posicao += len(ids)
        resultado[entidade] = {'cid': comp, 'rids': rids, 'teams': teams, 'entries': list(teams.values()),
                               'fieldblocks': cortes, 'groups': inscricoes, 'sources': provas,
                               'affiliations': afiliacoes, 'projected': projecao}
    return resultado


def receita(raw, competicoes, ids):
    linhas = raw.decode('utf8').splitlines()
    i, = (i for i, l in enumerate(linhas) if COUNTS.fullmatch(l))
    times, atletas = map(int, COUNTS.fullmatch(linhas[i]).groups())
    linhas[i] = f'game fl27 teams={times+len(ids)} players={atletas}'
    for dados in competicoes.values():
        rids = dados['rids']
        for campo in dados['fieldblocks']:
            linhas.append('fieldblock ' + ' '.join(map(str, campo)))
        for grupo in dados['groups']:
            rid = grupo['rid']
            tipo = SELECOES_REGIONAIS[dados['cid']][rid][0]
            linhas.extend((f'lphase {rids[0]} {rid} {5 if tipo == 4 else 2}', f'lpname {rid} {grupo["name"]}'))
        fim = 'Fase Nacional' if dados['cid'] == 878 else 'Fase siguiente · Interligas'
        linhas.extend((f'lphase {rids[0]} {rids[-1]} 2', f'lpname {rids[-1]} {fim}'))
    linhas.append('nopool ' + ' '.join(map(str, ids)))
    sep = '\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode('utf8')


def releitura_nopool(modules, banco, ids):
    sys.path.insert(0, str(PROJECT/'.work/ordem2-brasil/lua_vm'))
    from lupa.luajit21 import LuaRuntime

    lua = LuaRuntime(encoding=None)
    lua.globals()[b'receita_de_teste'] = (banco/'fl26world.txt').read_bytes()
    # O leitor usa io.open do Sider. Na bancada só a origem das linhas vem do Python.
    lua.execute(b'io.open=function() return {lines=function() return receita_de_teste:gmatch("[^\\r\\n]+") end,'
                b' close=function() end} end')
    fonte = (modules/'fl26clubs.lua').read_bytes()
    check(fonte.rstrip().endswith(b'return m'), 'Leitor fl26clubs.lua diverge do formato esperado')
    ler = lua.execute(fonte.rstrip().removesuffix(b'return m') + b'return read_world')
    _, nopool, *_ = ler(lua.table_from({b'sider_dir': b'bancada'}))
    ids_lidos = [nopool[i] for i in range(1, len(nopool)+1)]
    check(ids_lidos[-len(ids):] == ids, 'O leitor do fl26clubs não recebeu todos os TIDs da seleção')
    keep = WinDLL(str(modules/'fl26clubs.dll')).fl26_clubs_keep_out
    keep.argtypes = POINTER(c_uint32), c_int
    keep.restype = c_int
    v = (c_uint32*len(ids_lidos))(*ids_lidos)
    check(keep(v, len(v)) == len(set(ids_lidos)), 'O filtro de clubes truncou a lista nopool')
    return len(ids)


def montar(candidata, saida, join, work=TRABALHO):
    saida = saida.resolve()
    check(saida.is_relative_to(PROJECT/'.work') and not saida.exists(), 'Selecione uma nova saída de bancada')
    sider = candidata/'SiderAddons'
    mundo = sider/'livecpk/_FL26Brasil'
    db = table_dir(mundo)
    times, comps, regs, entradas = (index(db/f'{t}.bin', t) for t in TABELAS)
    temporada = competicoes(work)
    ids = [tid for dados in temporada.values() for tid in dados['entries']]
    check(not ({tid & 0x3fff for tid in ids} & {tid & 0x3fff for tid in times}),
          'Faixa reservada para os TIDs regionais ocupada')
    modelos = ((78800, 442, 52224, 64039, 152, 'UY_OFI_SELECCIONES', 'Copa Nacional de Selecciones OFI', 'U'),
               (78730, 439, 343, 64019, 150, 'PY_UFI_INTERLIGAS', 'Nacional de Interligas UFI', 'P'))
    for dados, (tm, cm, liga, copa, pais, codigo, rotulo, sigla) in zip(temporada.values(), modelos, strict=True):
        comp, rids = dados['cid'], dados['rids']
        check(comp not in comps and not set(rids) & regs.keys(), f'Faixa reservada para CID {comp} ocupada')
        check(bits(times[tm], 562, 9) == pais and not times[tm][83] & 128,
              f'Modelo de time {tm} não corresponde ao país ou é seleção FIFA')
        check(all(t in times for ts in dados['affiliations'].values() for t in ts),
              f'Filiação verificada ausente no banco do CID {comp}')
        recorrente = bytearray(comps[cm])
        recorrente[5], recorrente[7] = comp & 255, comp >> 8
        fixed(recorrente, 8, 28, codigo.encode())
        comps[comp] = bytes(recorrente)
        for rid, (tipo, n) in SELECOES_REGIONAIS[comp].items():
            linha = bytearray(regs[liga if tipo == 4 else copa])
            check(linha[9] == tipo, f'Modelo nativo incompatível para RID {rid}')
            linha[:8] = struct.pack('<4H', 0, rid, 0, 0)
            linha[8], linha[2320] = comp & 255, comp >> 8
            linha[11] = (linha[11] & 192) | n
            for i in range(20):
                fixed(linha, 20+115*i, 115, rotulo.encode())
            regs[rid] = bytes(linha)
        origem = next(row for row in entradas.values() if cid(row, 8, 11) == cm)
        inicio = max(entradas)
        for pos, (nome, tid) in enumerate(dados['teams'].items(), 1):
            time = bytearray(times[tm])
            struct.pack_into('<I', time, 8, tid)
            fixed(time, 368, 70, nome.encode())
            time[882:885] = f'{sigla}{pos:02}'.encode('ascii')
            times[tid] = bytes(time)
            row = bytearray(origem)
            struct.pack_into('<II', row, 0, tid, inicio+pos)
            row[8], row[9], row[11] = comp & 255, pos, comp >> 8
            entradas[inicio+pos] = bytes(row)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=saida.parent) as temporario:
        banco = Path(temporario)/'registro'
        destino = table_dir(banco)
        destino.mkdir(parents=True)
        for p in db.glob('*.bin'):
            shutil.copy2(p, destino/p.name)
        for n, tabela in zip(TABELAS, (times, comps, regs, entradas), strict=True):
            p = db/f'{n}.bin'
            (destino/p.name).write_bytes(empacotar(p, (tabela[k] for k in sorted(tabela))))
        # HOM-01-14 r10: o clone do time-modelo traz o técnico dele; cada seleção ganha o seu (Modo Editar)
        tecnicos.aplicar_pasta(destino)
        (banco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes(), temporada, ids))
        validacao = validate(mundo, banco)
        check(validacao['novos_clubes_sem_elenco'] == ids, 'A seleção recebeu um elenco permanente')
        check(all((db/f'{t}.bin').read_bytes() == (destino/f'{t}.bin').read_bytes()
                  for t in ('Player', 'PlayerAssignment')), 'As tabelas dos jogadores foram alteradas')
        vetores = []
        for dados in temporada.values():
            campo = testar(join, banco, dados['fieldblocks'], sider/'modules/brasil_config.lua')
            check([v[6:] for v in campo] == [g['teams'] for g in dados['groups']],
                  'O leitor da carreira mudou as equipes registradas')
            vetores.extend(campo)
        verificacao = {'native_field_sizes': [v[4] for v in vetores],
                       'regional_nopool': releitura_nopool(sider/'modules', banco, ids),
                       'counts': validacao['registros'], 'additions': validacao['adicionados'],
                       'sha256': {p.name: sha256(p.read_bytes()).hexdigest()
                                  for p in [*(destino/f'{n}.bin' for n in (*TABELAS, 'Player', 'PlayerAssignment')),
                                            banco/'fl26world.txt']}}
        rel = {'competitions': temporada, 'nopool': ids, 'verification': verificacao}
        (banco/'selecoes-regionais.json').write_text(json.dumps(rel, ensure_ascii=False, indent=2)+'\n', 'utf8')
        banco.rename(saida)
    return rel


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('candidata', 'saida', 'join'):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    print(montar(a.candidata.resolve(strict=True), a.saida, a.join.resolve(strict=True))['verification'])
