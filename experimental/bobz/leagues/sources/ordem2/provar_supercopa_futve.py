"""Compila e ensaia isoladamente a proposta da Supercopa venezuelana."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BANCADA=ROOT/'.work/ordem2-raiz/matriz-edicoes-2027'
sys.path.insert(0, str(ROOT / 'expansao/ordem2/uruguai'))
from test_nativo import ZIG, preparar_fonte


def aplicar(fonte):
    etapas = {
        'brasil_regional.h': [
            ('#include "supercopa_ofi_runtime.h"', '#include "supercopa_ofi_runtime.h"\n#include "supercopa_futve_runtime.h"'),
            ('  ven_elite_tick(year,day);', '  ven_elite_tick(year,day);\n  ven_super_tick(year,day);'),
        ],
        'fl26swiss.c': [
            ('static int ofi_super_ativa(void);', '#define VEN_SUPER 64131u\nstatic int ven_super_ativa(void);\n'
             'static uint32_t ven_super_campeao(int ano);\nstatic int ofi_super_ativa(void);'),
            ('  if (reg==64127 && ofi_super_ativa())', '  if (reg==VEN_SUPER && ven_super_ativa()) '
             'return ven_super_campeao(orc_cal_year());\n  if (reg==64127 && ofi_super_ativa())'),
            ('static uint32_t ccup_ko_winner(uint16_t reg)\n{',
             'static uint32_t ccup_ko_winner(uint16_t reg)\n{\n'
             '  if (reg==VEN_SUPER && ven_super_ativa()) return winner_now(reg);'),
            ('  if (reg==OFI_SUPER && ofi_super_ativa()) return 0;', '  if (reg==VEN_SUPER && ven_super_ativa()) return 0;'
             '\n  if (reg==OFI_SUPER && ofi_super_ativa()) return 0;'),
        ],
        'brasil_engine.h': [
            ('  if (cp==SRO_CP && sro_ativo)', '  if (cp==BR_LOCAL_CP+35 && ven_super_ativa()) return VEN_SUPER;'
             '\n  if (cp==SRO_CP && sro_ativo)'),
            ('  if (reg==SRO_RID && sro_ativo)', '  if (reg==VEN_SUPER && ven_super_ativa()) return BR_LOCAL_CP+35;'
             '\n  if (reg==SRO_RID && sro_ativo)'),
            ('  if (cp==SRO_CP) return sro_paginas(reg,kind,round,max);',
             '  if (cp==BR_LOCAL_CP+35) {\n'
             '    unsigned char* r=ko_round(VEN_SUPER,54);\n'
             '    if (!max || !ko_slots(r)) return 0;\n'
             '    const unsigned char* m=ko_match(*(const uint16_t*)(ko_slot(r,0)+2));\n'
             '    if (!m || *(const uint16_t*)(m+4)!=VEN_SUPER || *(const uint16_t*)(m+8)!=orc_cal_year()) return 0;\n'
             '    reg[0]=VEN_SUPER;kind[0]=54;round[0]=0;return 1;\n'
             '  }\n  if (cp==SRO_CP) return sro_paginas(reg,kind,round,max);'),
        ],
    }
    for nome, substituicoes in etapas.items():
        arquivo = fonte / nome
        texto = arquivo.read_text('utf8')
        for original, alterado in substituicoes:
            if texto.count(original) != 1:
                raise ValueError(f'Ponto de integração divergente em {nome}: {original}')
            texto = texto.replace(original, alterado)
        arquivo.write_text(texto, 'utf8')
    shutil.copy2(HERE / 'supercopa_futve_runtime.h', fonte)


def provar(fonte, pasta):
    pasta.mkdir()
    ensaio = pasta / 'ensaio'
    preparar_fonte(fonte, ensaio, {
        'fl26swiss.c': {'static void state_store(void)': '', 'static void state_sync(void)': ''},
        'brasil_regional.h': {
            'static int brreg_schedule_dates(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
            '                          int year, int today_idx, int first, int second, int latest, const char* label,\n'
            '                          const uint16_t requested[][2])':
            'return schedule_final(reg,kind,field,ties,year,today_idx,first,second,latest,requested);',
        },
    })
    exe = pasta / 'supercopa-futve.exe'
    subprocess.run([ZIG, 'cc', '-target', 'x86_64-windows-gnu', '-O2', '-UNDEBUG', '-fno-sanitize=undefined',
                    '-I', ensaio, HERE / 'test_supercopa_futve.c', '-o', exe, '-lkernel32'], check=True)
    subprocess.run([exe], cwd=pasta, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('fonte', type=Path)
    p.add_argument('--original', action='store_true')
    p.add_argument('--saida', type=Path)
    a = p.parse_args()
    with tempfile.TemporaryDirectory(dir=BANCADA) as tmp:
        pasta = Path(tmp)
        fonte = a.fonte.resolve(strict=True)
        if not a.original:
            destino = a.saida.resolve() if a.saida else pasta / 'fontes'
            if not destino.is_relative_to(BANCADA):
                raise ValueError('Grave a montagem apenas na área da proposta')
            shutil.copytree(fonte, destino, ignore=shutil.ignore_patterns('*.dll', '*.exe', '*.o', '*.lib'))
            aplicar(destino)
            subprocess.run([ZIG, 'cc', '-shared', '-target', 'x86_64-windows-gnu', '-O2', '-s',
                            '-o', 'fl26brasil.dll', 'fl26swiss.c', '-lkernel32'], cwd=destino, check=True)
            fonte = destino
        provar(fonte, pasta / 'prova')


if __name__ == '__main__':
    main()
