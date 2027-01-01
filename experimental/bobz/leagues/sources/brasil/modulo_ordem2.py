"""Aplica a regra regional sobre a fonte da ordem 1, testa e entrega a DLL da bancada."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from montar_receita import DIR, require


def aplicar_fontes(brasil):
    arquivo = brasil/'brasil_regional.h'
    fonte = arquivo.read_text('utf8')
    assinatura = 'static int brreg_build_renewed_field('
    include = '#include "sorteio_verde.h"'
    if include not in fonte:
        require(fonte.count(assinatura)==1, 'Fonte brasileira sem registrador de virada conhecido')
        inicio = fonte.index('  if (league == 1020) {', fonte.index(assinatura))
        fim = fonte.index('  if (league == 1021) {', inicio)
        require('brreg_pick_block(st, norte' in fonte[inicio:fim], 'Seleção regional da base desconhecida')
        fonte = fonte[:inicio] + ('  if (league == 1020)\n'
                '    return br_verde_renovar(st, excluded, nexcl, check_registered, out);\n') + fonte[fim:]
        arquivo.write_text(fonte.replace(assinatura, include+'\n\n'+assinatura),'utf8')
    shutil.copyfile(DIR/'sorteio_verde.h', brasil/'sorteio_verde.h')


def construir(candidata,saida,zig):
    raiz = DIR.parents[1]
    capacidade = DIR.parent/'capacidade'
    nome = 'fl26brasil.dll'
    origem = candidata/'SiderAddons/modules'/nome
    editor = Path('FL26 Mod Studio/pack/modules')/nome
    require(origem.read_bytes()==(candidata/editor).read_bytes(),'As DLLs de origem divergem')
    require(not saida.exists() and not saida.resolve().is_relative_to(candidata.resolve()),'Escolha nova saída externa')
    saida.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=saida.parent) as temp:
        temp=Path(temp)
        src=temp/'brasil'
        shutil.copytree(raiz/'framework/src/brasil',src)
        shutil.copyfile(capacidade/'regulamentos.h',src/'regulamentos.h')
        subprocess.run(['git','apply','--no-index','--whitespace=error',capacidade/'bezinha-grade.patch'],cwd=src,check=True)
        compilar=[zig.resolve(),'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',nome,'fl26swiss.c','-lkernel32']
        subprocess.run(compilar,cwd=src,check=True)
        require((src/nome).read_bytes()==origem.read_bytes(),'A fonte recompilada não representa a DLL da candidata')
        aplicar_fontes(src)
        subprocess.run(compilar,cwd=src,check=True)
        teste=src/'sorteio.exe'
        subprocess.run([zig.resolve(),'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                        '-I',src,DIR/'test_sorteio_verde.c','-o',teste,'-lkernel32'],cwd=src,check=True)
        log=subprocess.run([teste],check=True,capture_output=True,text=True).stdout.strip()
        camada=temp/'camada'
        for rel in (editor,Path('SiderAddons/modules')/nome):
            (camada/rel).parent.mkdir(parents=True)
            shutil.copyfile(src/nome,camada/rel)
        provas=camada/'Conferencia'
        provas.mkdir()
        resultado={'base_sha256':sha256(origem.read_bytes()).hexdigest(),'dll_sha256':sha256((src/nome).read_bytes()).hexdigest(),
                   'viradas':[2027,2028,2029],'ensaio':log}
        (provas/'sorteio-verde-ordem2.json').write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+'\n','utf8')
        camada.rename(saida)
    return resultado


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--zig',type=Path,default=DIR.parents[1]/'.work/zig-0.15.2/ziglang/zig.exe')
    a=p.parse_args()
    print(construir(a.candidata,a.saida,a.zig))
