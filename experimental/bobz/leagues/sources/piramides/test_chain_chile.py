"""Executa a escrita dos dois campos e dos slots dos promovidos, após o passe da engine."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from chile_chain import ZIG16
from pacena import DIR,PROJECT


def testar(src,destino):
    src=Path(src);pasta=destino/'chain-replay';pasta.mkdir()
    for name in ('fl26chain.c','fl26layout.h','ascenso_chain.h','ascenso_chain_movimentos.h'):
        shutil.copyfile(src/name,pasta/name)
    def alterar(file,antes,depois):
        p=pasta/file
        s=p.read_text('utf8')
        if s.count(antes)!=1:raise ValueError(antes)
        p.write_text(s.replace(antes,depois),'utf8')
    for name,ret in [('static int reg_list(uint16_t id, uint32_t* out)','readlist(id,out)'),
                     ('static void write_list(uint16_t id, uint32_t* l, int n, uint64_t flag)','writelist(id,l,n,flag)')]:
        k=name+'\n{';alterar('fl26chain.c',k,k+'\n  return '+ret+';')
    alterar('fl26chain.c','static unsigned char* block(void) {','static unsigned char* block(void) { return blk;')
    alterar('ascenso_chain_movimentos.h','club_fn club=(club_fn)(uintptr_t)(g_base+CLUB_RVA);','club_fn club=club_record;')
    alterar('fl26layout.h','static int lay_slot_bits(void)\n{','static int lay_slot_bits(void)\n{\n  return 9;')
    exe=destino/'chain-chile.exe'
    subprocess.run([ZIG16,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',pasta,DIR/'test_chain_chile.c','-o',exe,'-lkernel32'],check=True)
    subprocess.run([exe],check=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-seis') as tmp:
        testar(Path(sys.argv[1]),Path(tmp))
