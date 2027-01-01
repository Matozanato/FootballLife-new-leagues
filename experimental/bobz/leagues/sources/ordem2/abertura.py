"""Compõe a abertura doméstica documentada em uma cópia de desenvolvimento."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import zlib

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR.parent))
from bezinha.montar import montar
from expandir import PROJECT, assemble, check, cid, index, load, table_dir, u32, validate
from integrar_candidata import uniformes_provisorios, vincular_escudos

PY = json.loads((DIR / 'paraguai_2027.json').read_text('utf8'))
FONTE = 'https://www.apf.org.py/noticias/{}'


def clubes_apf():
    clubes = []
    dados = {'atletas': {}, 'tecnicos': {}, 'jogos': [], 'fonte': FONTE,
             'federacao': 'APF', 'campo_registro': 'indice_local_na_lista', 'numeros_publicados': False}
    for t in PY['clubes']:
        nome = t['nome']
        clubes.append([t['id'], nome, nome, nome, t['cidade'], t['sigla']])
        dados['tecnicos'][nome] = (t['tecnico'], t['sumula'])
        atletas = dados['atletas'][nome] = {}
        for grupo in ('titulares','reservas','outros'):
            for jogador in t.get(grupo, []):
                i = len(atletas) + 1
                referencia = t['outra_sumula'] if grupo == 'outros' else t['sumula']
                atletas[i] = [jogador, i, grupo, '', referencia, 1,
                              i == 1 or jogador in ('Rigoberto Valenzuela','Júnior Aguilar')]
    return clubes, dados


def salvar_tabela(path, rows):
    raw = b''.join(rows)
    header = path.read_bytes()[:8]
    if header[3:8] == b'WESYS':
        packed = zlib.compress(raw)
        raw = header + struct.pack('<II', len(packed), len(raw)) + packed
    path.write_bytes(raw)


def projetar_entradas(rows):
    # A posição de abertura ocupa o mesmo registro em todas as ligas que conservam o tamanho.
    trocas = {
        229: {73505:73516, 73509:73518},
        230: {73516:73505, 73518:73509, 73512:73527, 73517:73531, 73526:77724},
        231: {73527:73512, 73531:73517, 73537:77725, 73540:77726},
        234: {73579:73590, 73581:73591},
        235: {73590:73579, 73591:73581},
    }
    antes = {c: {} for c in trocas}
    for row in rows:
        c = cid(row,8,11)
        if c in antes:
            antes[c][row[9]] = u32(row,0)
    for (c, por_posicao), n in zip(antes.items(), (12,16,17,16,14), strict=True):
        check(set(por_posicao)==set(range(1,n+1)) and len(set(por_posicao.values()))==n
              and trocas[c].keys() <= set(por_posicao.values()), f'Inscrição de origem inesperada no CID {c}')
    depois = []
    for row in rows:
        alterado = trocas.get(cid(row,8,11), {}).get(u32(row,0))
        depois.append(struct.pack('<I',alterado) + row[4:] if alterado else row)
    novo = bytearray(next(r for r in rows if cid(r,8,11)==231 and r[9]==17))
    struct.pack_into('<II',novo,0,73526,max(u32(r,4) for r in rows)+1)
    novo[9] = 18
    depois.append(bytes(novo))
    for c in antes:
        ids = [u32(r,0) for r in depois if cid(r,8,11)==c]
        check(len(ids)==len(set(ids)) and set(trocas[c].values())<=set(ids), f'Campo final inválido no CID {c}')
    return depois


def aplicar(candidata):
    candidata = candidata.resolve(strict=True)
    check(candidata.is_relative_to(PROJECT/'.work') or
          (candidata.parent == PROJECT/'entregas' and candidata.name.startswith('Ordem 2')),
          'Selecione uma cópia de desenvolvimento da ordem 2')
    mundo = candidata/'SiderAddons/livecpk/_FL26Brasil'
    runtime = candidata/'SiderAddons/modules/fl26world.txt'
    receita = (mundo/'fl26world.txt').read_bytes()
    check(runtime.read_bytes()==receita,'Receitas divergentes na entrada')
    conf = candidata/'Conferencia/ordem2'
    check(not (conf/'abertura.json').exists(),'A abertura já foi instalada')
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work') as pasta:
        tmp = Path(pasta)
        clube, dados = clubes_apf()
        ledger = tmp/'elencos-apf.csv'
        resumo = montar(mundo,tmp/'novos',ledger,clubes=clube,dados=dados,modelo=73527)
        assemble(mundo,tmp/'novos',tmp/'mundo')
        alvo = tmp/'mundo'
        db = table_dir(alvo)
        ent = db/'CompetitionEntry.bin'
        salvar_tabela(ent,projetar_entradas(load(ent)))
        regs = index(db/'CompetitionRegulation.bin','CompetitionRegulation')
        check(regs[343][11]==17 and cid(regs[343],8,2320)==231,'Tamanho da Primera B divergente')
        r = bytearray(regs[343])
        r[11] = 18
        regs[343] = r
        salvar_tabela(db/'CompetitionRegulation.bin', regs.values())
        rec = alvo/'fl26world.txt'
        original = rec.read_bytes()
        linha, = [s for s in original.splitlines() if s.startswith(b'league 343 ')]
        check(b' clubs=17 ' in linha,'Receita da Primera B divergente')
        rec.write_bytes(original.replace(linha,linha.replace(b' clubs=17 ', b' clubs=18 ')))
        banco = validate(alvo)
        # O editor grava UniformParameter e UniColor antes de gerar as definições de cada clube.
        rel_uniforme = Path('common/character0/model/character/uniform/team')
        for nome in ('UniformParameter.bin','UniColor.bin'):
            origem = mundo/rel_uniforme/nome
            (alvo/rel_uniforme).mkdir(parents=True,exist_ok=True)
            shutil.copy2(origem,alvo/rel_uniforme/nome)
        uniformes_provisorios(alvo,ledger,candidata/'FL26 Mod Studio/FL26ModStudio.exe')
        vincular_escudos(alvo, {t['id'] for t in PY['clubes']},DIR/'escudos')
        campos = {c:[u32(r,0) for r in load(ent) if cid(r,8,11)==c] for c in (229,230,231,234,235)}
        relatorio = {'edicao':'abertura projetada 2027 em 27/11/2026','campos':campos,
                     'banco':banco['registros'],'elencos_apf':resumo,
                     'numeracao':'Sequencial provisória. A coluna camisa_sumula está vazia porque as súmulas não informam os números.',
                     'uruguai':'Plaza e Rentistas sobem. Cerro Largo ocupa provisoriamente a vaga ainda em disputa no playoff do terceiro acesso.'}
        for f in alvo.rglob('*'):
            if f.is_file():
                dest = mundo/f.relative_to(alvo)
                if not dest.exists() or dest.read_bytes()!=f.read_bytes():
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(f,dest)
        runtime.write_bytes(rec.read_bytes())
        conf.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ledger,conf/ledger.name)
        (conf/'abertura.json').write_text(json.dumps(relatorio,ensure_ascii=False,indent=2)+'\n','utf8')
    return campos


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidata',type=Path)
    args=parser.parse_args()
    print({c:len(ids) for c,ids in aplicar(args.candidata.resolve()).items()})
