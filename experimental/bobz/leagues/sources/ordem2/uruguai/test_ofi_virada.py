"""Confere a inscrição das duas divisões após os resultados reais da OFI."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from ofi import classificar, OFI, equipes
from torneios_ofi import config_a
from test_nativo import DIR, PROJECT, ZIG, preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fontes'
    preparar_fonte(fonte,src,{'ofi_virada.h':{
        'static void ofi_a_publicar(const uint32_t* campo)':'inscrever_a(campo);return;',
    }})
    exe=pasta/'ofi-virada.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_ofi_virada.c','-o',exe,'-lkernel32'],check=True)
    _,grade,_,chave=config_a()
    r=classificar()
    quartas=[j for j in OFI['jogos']['B'] if j['fase']=='quartas']
    v=[*r['A']['copa_auf_e_permanencia'],*r['B']['semifinalistas'],
       *sorted(equipes(quartas)-set(r['B']['semifinalistas']))]
    entrada=[len(grade),*grade,len(chave),*chave,*v]
    subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/ofi-super') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
