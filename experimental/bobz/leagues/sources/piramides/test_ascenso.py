"""Ensaia os regulamentos do Ascenso pela inscrição e pelo tick de fases da DLL."""
from pathlib import Path
import subprocess
import sys
import tempfile

from ascenso_chile import FIXTURES,formatos
from pacena import DIR,PROJECT,ZIG
from test_copa_chile import instrumentar


def testar(fonte,destino):
    src=instrumentar(fonte,destino/'ascenso-replay')
    p=src/'brasil_regional.h';s=p.read_text('utf8')
    a='  orc_register(reg, year, label);'
    if s.count(a)!=1:raise ValueError(a)
    p.write_text(s.replace(a,'  registrar(reg);'),'utf8')
    exe=destino/'ascenso.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-DSTATE_OFF','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_ascenso.c','-o',exe,'-lkernel32'],check=True)
    campo=sorted({id for rodada in FIXTURES for _,a,b,*_ in rodada for id in (a,b)})
    v=[]
    for spec in formatos(campo):v.extend([len(spec),*spec])
    for rodada in FIXTURES:
        for _,a,b,x,y in rodada:v.extend((a,b,x,y))
    subprocess.run([exe],input=' '.join(map(str,v)),text=True,check=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-seis') as tmp:
        testar(Path(sys.argv[1]),Path(tmp))
