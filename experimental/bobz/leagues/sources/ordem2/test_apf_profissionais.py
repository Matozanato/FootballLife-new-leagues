"""Reexecuta as campanhas e a troca Honor–Intermedia na bancada nativa."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from apf_profissionais import DIR, EDICAO, HONOR, PROJECT, ZIG
from apf_honor_integrar import grade
from caliente_integrar import dia

sys.path.insert(0, str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte, join, pasta):
    src = pasta/'fonte'
    preparar_fonte(fonte, src, {'fl26swiss.c': {
        'static int abs_day(void)': 'return (year_test-2026)*365+day_test;',
        'static int rec_day(unsigned char* blk, uint16_t id)': 'return id<=qtd?(int)datas[id]:-1;'}})
    exe = pasta/'apf-profissionais.exe'
    subprocess.run([ZIG, 'cc', '-target', 'x86_64-windows-gnu', '-O2', '-UNDEBUG',
                    '-fno-sanitize=undefined', '-I', join, '-I', src,
                    DIR/'test_apf_profissionais.c', '-o', exe, '-lkernel32'], check=True)
    inter = EDICAO['intermedia']
    g, _, _ = grade()
    entrada = [len(g), *g, *HONOR['clubes'].values(), *inter['campo']]
    for _, a, b, d, x, y in HONOR['partidas'] + inter['jogos']:
        entrada.extend((a, b, dia(d), 255 if x is None else x, 255 if y is None else y))
    for variante in ('0', '2'):
        subprocess.run([exe, variante], input=' '.join(map(str, entrada)), text=True, check=True, cwd=pasta)


if __name__ == '__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/paraguai') as tmp:
        testar(*(Path(x).resolve(strict=True) for x in sys.argv[1:]), Path(tmp))
