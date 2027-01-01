"""Replay dos 130 jogos da OFI A e de um título alternativo na fonte nativa."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from ofi import OFI,classificar
from torneios_ofi import config_a
from modulo_ofi import aplicar_fontes
from test_nativo import preparar_fonte,PROJECT,ZIG,DIR


def testar(fonte,destino):
    src=destino/'ofi-fonte';preparar_fonte(fonte,src,{'fl26swiss.c':{
      'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=130?dates[id]:-1;'}})
    exe=destino/'ofi-a.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                    DIR/'test_ofi_a.c','-o',exe,'-lkernel32'],check=True)
    grupos,g,_,k=config_a(False)
    data=[len(g),*g,len(k),*k,*(t for arr in grupos.values() for t in arr)]
    phases={'grupos':0,'oitavas':50,'quartas':51,'semis':52,'final':53,'permanencia':49}
    for j in OFI['jogos']['A']:
        data.extend([phases[j['fase']],j['rodada'],j['local'],j['visitante'],*j['gols'],*j.get('penaltis',[0,0])])
    data.extend(classificar()['A']['copa_auf_e_permanencia'])
    for alt in range(2):
        subprocess.run([exe,str(alt)],input=' '.join(map(str,data)),text=True,check=True,cwd=destino)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-auf') as tmp:
        destino=Path(tmp);f=Path(sys.argv[1]).resolve()
        if '--compor' in sys.argv:
            shutil.copytree(f,destino/'brasil');f=destino/'brasil';aplicar_fontes(f)
        testar(f,destino)
