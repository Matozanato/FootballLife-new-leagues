"""Confere os campos andinos publicados e executa o código da composição."""
from pathlib import Path
from hashlib import file_digest
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

PROJECT = Path(__file__).resolve().parents[2]
RAIZ = PROJECT / '.work/ordem2-raiz'
CERCADO = RAIZ / 'peru-departamentos/rota-adicional-2027'
MATRIZ = RAIZ / 'matriz-edicoes-2027'


def cercado(fonte):
    sys.path[:0] = [str(CERCADO), str(PROJECT / 'expansao/ordem2/uruguai')]
    from provar_runtime import entradas
    from test_nativo import ZIG, preparar_fonte

    with TemporaryDirectory(dir=RAIZ) as tmp:
        palco = Path(tmp)
        src = palco / 'fonte'
        preparar_fonte(fonte, src, {
            'copa_peru_runtime.h': {
                'static void cperu_listar(uint16_t r,const uint32_t* campo,unsigned n)':
                    'lista(r,campo,n);return;',
            },
            'brasil_engine.h': {
                'static uint32_t br_registered_team(uint32_t id)': 'return clube_teste(id);',
            },
        })
        teste = shutil.copy2(CERCADO / 'test_cercado.c', palco)
        exe = palco / 'cercado.exe'
        subprocess.run([ZIG, 'cc', '-O2', '-UNDEBUG', '-fno-sanitize=undefined',
                        '-I', src, teste, '-o', exe, '-lkernel32'], cwd=palco, check=True)
        jogos = entradas()
        for caso in ('legado', 'real', 'alternativo', 'parcial', 'incompleto',
                     'sem_cadastro', 'legado_existente'):
            subprocess.run([exe, caso], input=jogos, text=True, cwd=palco, check=True)


def pichincha(fonte, candidata):
    recibo = candidata / 'Conferencia/ordem2/capacidade-inscricoes-compostas.json'
    join = PROJECT / json.loads(recibo.read_bytes())['fonte_join'] if recibo.is_file() else MATRIZ / 'anfa-admissoes/join'
    with (join/'fl26join.dll').open('rb') as compilada, (candidata/'SiderAddons/modules/fl26join.dll').open('rb') as instalada:
        if file_digest(compilada,'sha256').digest()!=file_digest(instalada,'sha256').digest():
            raise ValueError('A fonte da prova não corresponde ao Join instalado')
    py = [sys.executable, '-X', 'utf8', '-B']
    if not (candidata/'Conferencia/ordem2/pichincha-abertura-copia-integrada.json').is_file():
        subprocess.run([*py, MATRIZ / 'pichincha/prova_carreira.py', fonte],
                       cwd=PROJECT, check=True)
    subprocess.run([*py, MATRIZ / 'pichincha-nativo/provar_pichincha_nativo.py',
                    fonte, join, candidata],
                   cwd=PROJECT, check=True)


if __name__ == '__main__':
    etapa, fonte, candidata = sys.argv[1:]
    fonte, candidata = (Path(p).resolve(strict=True) for p in (fonte, candidata))
    if etapa == 'cercado':
        cercado(fonte)
    elif etapa == 'pichincha':
        pichincha(fonte, candidata)
    else:
        raise SystemExit(f'Etapa desconhecida: {etapa}')
