"""Cruza inscrições dos dois bancos e prepara o campo boliviano na receita de bancada."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import tempfile

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR.parent))
from expandir import BASE, PROJECT, RECIPE, cid, index, read_world, table_dir, u32

GIGA = PROJECT / '.work/gigapack-1.0/fontes/SiderAddons/livecpk/_FL26Megapack'
FONTES = json.loads((DIR / 'campos_2026.json').read_text('utf8'))


def catalogo(raiz):
    db = table_dir(raiz)
    _, ligas, _ = read_world(raiz / RECIPE)
    clubes = {i: r[0x170:0x1b6].split(b'\0')[0].decode('utf8')
              for i, r in index(db / 'Team.bin', 'Team').items()}
    regs = {rid: cid(r, 8, 2320) for rid, r in index(
        db / 'CompetitionRegulation.bin', 'CompetitionRegulation').items()}
    campos = defaultdict(list)
    for r in index(db / 'CompetitionEntry.bin', 'CompetitionEntry').values():
        campos[cid(r, 8, 11)].append((r[9], u32(r, 0)))
    saida = {}
    for pais, ficha in FONTES.items():
        locais = {rid: l for rid, l in ligas.items() if l.get('country') == ficha['pais']}
        if pais == 'chile':
            locais[67] = {'name': 'Primera División (nativa)', 'cup': 68}
        detalhes = {}
        for rid, l in locais.items():
            c = regs[rid]
            torneios = {tipo: {'rid': l[tipo], 'cid': regs[l[tipo]]}
                        for tipo in ('cup', 'scup', 'lcup') if l.get(tipo)}
            ids = [i for _, i in sorted(campos[c])]
            if len(ids) != len(set(ids)):
                raise ValueError(f'Inscrição duplicada em {pais}, CID {c}')
            equipes = {i: clubes[i] for i in ids}
            ref = ficha['edicoes'].get(str(rid))
            item = {'rid': rid, 'cid': c, 'nome': l['name'], 'copas_da_linha': torneios,
                    'clubes': equipes}
            if ref is not None:
                item['nomes_da_edicao_ausentes'] = sorted(set(ref) - set(equipes.values()))
                item['nomes_excedentes'] = sorted(set(equipes.values()) - set(ref))
            detalhes[str(rid)] = item
        saida[pais] = detalhes
    return saida


def comparar(vigente, giga):
    diferencas = []
    for pais in FONTES:
        for reg in sorted(vigente[pais].keys() | giga[pais].keys(), key=int):
            atual = vigente[pais].get(reg)
            anterior = giga[pais].get(reg)
            if atual != anterior:
                diferencas.append({'pais': pais, 'rid': int(reg),
                                   'vigente': atual, 'gigapack': anterior})
    return diferencas


def integrar(receita):
    """Receita fl26world completa; pode receber o resultado dos demais passes."""
    linhas = receita.splitlines(keepends=True)
    pos = [i for i, linha in enumerate(linhas) if linha.startswith(b'league 223 ')]
    if len(pos) != 1:
        raise ValueError('Liga profissional boliviana ausente ou repetida')
    linha = linhas[pos[0]]
    campos = dict(item.split(b'=', 1) for item in linha.split(b' name=')[0].split()[2:])
    esperado = {b'cid': b'221', b'country': b'145', b'clubs': b'16', b'cup': b'538',
                b'cuptop': b'223', b'cupall': b'1'}
    if any(campos.get(k) != v for k, v in esperado.items()):
        raise ValueError('Contrato boliviano divergente')
    antigo, novo = b' cuplow=429 cupn=32 ', b' cuplow=0 cupn=16 '
    if antigo in linha:
        linhas[pos[0]] = linha.replace(antigo, novo)
    elif novo not in linha:
        raise ValueError('Origem ou capacidade da copa boliviana divergente')
    return b''.join(linhas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--giga', type=Path, default=GIGA)
    parser.add_argument('--saida', type=Path, required=True)
    args = parser.parse_args()
    atual, giga = catalogo(args.base), catalogo(args.giga)
    dif = comparar(atual, giga)
    divergencias = [(p,r) for p, ligas in atual.items() for r, l in ligas.items()
                    if l.get('nomes_da_edicao_ausentes') or l.get('nomes_excedentes')]
    copa = atual['bolivia']['223']
    if ('bolivia','223') in divergencias or len(copa['clubes']) != 16:
        raise ValueError('Campo boliviano de 2026 diverge da fonte')
    receita_base = (args.base / RECIPE).read_bytes()
    if args.base.parent.name == 'livecpk':
        espelho = args.base.parent.parent / 'modules' / RECIPE
        if espelho.exists() and espelho.read_bytes() != receita_base:
            raise ValueError('As cópias da receita de origem divergem')
    nova = integrar(receita_base)
    rel = {'base':str(args.base), 'gigapack':str(args.giga), 'vigente':atual,
           'diferencas_gigapack':dif, 'divergencias_nas_edicoes_conferidas':divergencias,
           'sha256_receita_candidata':hashlib.sha256(nova).hexdigest()}
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    if args.saida.exists():
        raise FileExistsError(args.saida)
    with tempfile.TemporaryDirectory(dir=args.saida.parent) as pasta:
        stage = Path(pasta) / 'bancada'
        for sub in ['livecpk/_FL26Brasil', 'modules']:
            (stage / sub).mkdir(parents=True)
            (stage / sub / RECIPE).write_bytes(nova)
        (stage / 'auditoria.json').write_text(json.dumps(rel, ensure_ascii=False, indent=2), 'utf8')
        stage.rename(args.saida)
    print(f'{sum(map(len,atual.values()))} ligas, {len(dif)} diferenças do GigaPack, '
          f'{len(divergencias)} campos divergentes das edições conferidas. {args.saida}')


if __name__ == '__main__':
    main()
