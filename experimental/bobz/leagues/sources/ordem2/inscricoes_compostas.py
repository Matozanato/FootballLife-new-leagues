"""Compila e publica o Join com capacidade para os blocos da candidata composta."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from abertura import PROJECT, check
from caliente_integrar import ZIG
from caliente_publicar import gravar
from test_campos_seriados import testar_carga


def compor(origem,destino):
    shutil.copytree(origem,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(PROJECT/'expansao/piramides/campos_seriados.h',destino)
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',
                    'fl26join.dll','fl26join.c','-lkernel32'],cwd=destino,check=True)


def publicar(candidata,origem,destino):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    sider=candidata/'SiderAddons'
    nome='fl26join.dll'
    arquivos=(sider/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
    anterior=(origem/nome).read_bytes()
    check(all(p.read_bytes()==anterior for p in arquivos),'Join anterior divergente')
    n=testar_carga(destino,sider/'livecpk/_FL26Brasil',sider/'modules/brasil_config.lua',
                   sider/'modules/fl26brasil.dll')
    dll=(destino/nome).read_bytes()
    recibo=candidata/'Conferencia/ordem2/capacidade-inscricoes-compostas.json'
    check(not recibo.exists(),'Capacidade de inscrições já publicada')
    dados={'fonte_join':destino.relative_to(PROJECT).as_posix(),'blocos':n,
           'sha256_join':sha256(dll).hexdigest(),'sha256_anterior':sha256(anterior).hexdigest()}
    gravar({**dict.fromkeys(arquivos,dll),recibo:(json.dumps(dados,indent=2)+'\n').encode()},
           {**dict.fromkeys(arquivos,anterior),recibo:None})
    return dados


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('origem',type=Path);p.add_argument('destino',type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args()
    origem,destino=a.origem.resolve(strict=True),a.destino.resolve()
    if a.publicar:
        print(publicar(a.publicar.resolve(strict=True),origem,destino))
    else:
        compor(origem,destino)
