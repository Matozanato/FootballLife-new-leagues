"""Testa o melhor perdedor histórico e duas edições completas da OFI B."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from ofi_b import JOGOS,configurar
from test_nativo import DIR,PROJECT,ZIG,preparar_fonte


def testar(fonte,destino):
    src=destino/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'ofi_b_runtime.h':{
            'static void ofib_cadastrar_grupo(uint16_t rid,const uint32_t* campo)':'grupos_test(rid,campo);return;',
        },
    })
    exe=destino/'ofi-b.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                    DIR/'test_ofi_b.c','-o',exe,'-lkernel32'],check=True)
    ed=configurar(False)
    nums=[tid for _,g in ed['cortes'] for tid in g]
    for j in JOGOS:
        if j['fase']=='preliminar':
            nums.extend((j['rodada'],j['local'],j['visitante'],*j['gols'],*j.get('penaltis',(0,0))))
    subprocess.run([exe],input=' '.join(map(str,nums)),text=True,cwd=destino,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-auf') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
