"""Executa o calendário, a final e a troca anual na fonte da candidata."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from test_nativo import DIR, PROJECT, ZIG, preparar_fonte


def testar(fonte, pasta):
    src=pasta/'fontes'
    preparar_fonte(fonte,src,{'brasil_regional.h':{
        'static int brreg_schedule_dates(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
        '                          int year, int today_idx, int first, int second, int latest, const char* label,\n'
        '                          const uint16_t requested[][2])':
        'return agendar_test(reg,kind,field,ties,year,today_idx,first,second,latest,requested);',
    }})
    exe=pasta/'ofi-super.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_supercopa_ofi.c','-o',exe,'-lkernel32'],check=True)
    subprocess.run([exe],cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/ofi-super') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
