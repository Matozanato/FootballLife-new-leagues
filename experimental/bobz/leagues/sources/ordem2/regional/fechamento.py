"""Instala a retenção das 16 vagas do Regional após a virada."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from capacidade import DIR, PROJECT, check
from brasil.adesao_paulista import gravar

BANCO=PROJECT/'.work/ordem2-raiz/regional/ensaio-02'
ZIG=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
DLL='fl26brasil.dll'


def compor(origem, destino):
    shutil.copytree(origem,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    header=destino/'trfa_chaves.h'
    check(header.exists() and '#define TRFA_FECHO' not in header.read_text('utf8'),
          'A origem precisa conter a chave do Regional sem o fechamento')
    shutil.copy2(DIR/'chaves.h',header)
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',DLL,
                    'fl26swiss.c','-lkernel32'],cwd=destino,check=True)


def publicar(candidata, origem, fonte):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata de desenvolvimento')
    mundos=(candidata/'SiderAddons/modules',candidata/'FL26 Mod Studio/pack/modules')
    p=[m/DLL for m in mundos]
    back={a:a.read_bytes() for a in p}
    check(all(x==(origem/DLL).read_bytes() for x in back.values()),'A composição anterior diverge')
    replay=subprocess.check_output([sys.executable,'-X','utf8','-B',DIR/'test_capacidade.py',BANCO,fonte,'--ja-aplicado'],
                                   text=True,encoding='utf8')
    check('16 vagas permanecem legíveis' in replay,'Retenção de virada não foi reproduzida')
    dll=(fonte/DLL).read_bytes()
    dados=dict.fromkeys(p,dll)
    rel={'cid':825,'edicao':2026,'arquivo':65514,'vagas_federal_a':4,'vagas_interior':12,
         'banco':BANCO.relative_to(PROJECT).as_posix(),'replay':replay.splitlines(),
         'sha256_dll':sha256(dll).hexdigest()}
    conf=candidata/'Conferencia/ordem2/regional-fechamento.json'
    check(not conf.exists(),'Fechamento do Regional já publicado')
    dados[conf]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{**back,conf:None}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destino',type=Path)
    p.add_argument('origem',type=Path)
    p.add_argument('--publicar',type=Path,metavar='FONTE')
    a=p.parse_args()
    raiz=a.origem.resolve(strict=True)
    if a.publicar:
        print(publicar(a.destino.resolve(strict=True),raiz,a.publicar.resolve(strict=True)))
    else:
        compor(raiz,a.destino.resolve())
