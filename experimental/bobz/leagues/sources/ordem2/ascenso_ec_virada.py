"""Compõe e publica a troca anual de dois clubes entre a Série B e o Ascenso."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from abertura import PROJECT, check
from caliente_integrar import ZIG
from caliente_publicar import gravar

DIR=Path(__file__).resolve().parent


def testar(fonte):
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        exe=Path(tmp)/'ascenso-join.exe'
        subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG',
                        '-I',fonte,DIR/'test_ascenso_ec_join.c','-o',exe],check=True)
        return subprocess.run([exe],capture_output=True,text=True,encoding='utf8',check=True).stdout.strip()


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'ascenso_ec_join.h',saida)
    alvo=saida/'fl26join.c';s=alvo.read_text('utf8')
    for a,b,n in (
        ('static int simon_moved, colombia_moved, lpf_moved;',
         'static int simon_moved, colombia_moved, lpf_moved, asc_ec_moved;',1),
        ('  if (lpf_moved && (id==30','  if (asc_ec_moved && (id==341 || id==62991 || id==62992)) return 1;\n  if (lpf_moved && (id==30',1),
        ('#include "liga_profesional_join.h"','#include "liga_profesional_join.h"\n#include "ascenso_ec_join.h"',1),
        ('simon_moved=0;colombia_moved=0;lpf_moved=0;','simon_moved=0;colombia_moved=0;lpf_moved=0;asc_ec_moved=0;',2),
        ('  if (newyear) colombia_exchange();','  if (newyear) {colombia_exchange();asc_ec_exchange();}',1),
    ):
        check(s.count(a)==n,'Ponto de abertura da Série B divergente '+a)
        s=s.replace(a,b)
    alvo.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26join.dll',
                    'fl26join.c','-lkernel32'],cwd=saida,check=True)


def publicar(candidata,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    conf=candidata/'Conferencia/ordem2'
    check((conf/'ascenso-equador.json').is_file(),'O Ascenso ainda não está instalado')
    nome='fl26join.dll';dll=(candidata/'SiderAddons/modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
    check(all(p.read_bytes()==(anterior/nome).read_bytes() for p in dll),'Join de origem divergente')
    novo=(fonte/nome).read_bytes();dados=dict.fromkeys(dll,novo)
    rel={'rids':[341,62991,62992],'teste':testar(fonte),'sha256':sha256(novo).hexdigest(),
         'limites':['Usa mérito esportivo do quadrangular. Decisões da FEF sobre licenças precisam de atualização de dados.',
                    'No campo projetado, os dois clubes que descem ocupam as vagas dos promovidos até sair o novo enquadramento provincial.']}
    dados[conf/'virada-ascenso-equador.json']=(json.dumps(rel,indent=2,ensure_ascii=False)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('anterior','fonte'):p.add_argument(k,type=Path)
    sel=p.add_mutually_exclusive_group()
    sel.add_argument('--publicar',type=Path);sel.add_argument('--teste',action='store_true')
    a=p.parse_args();antes=a.anterior.resolve();fonte=a.fonte.resolve()
    if a.publicar:print(publicar(a.publicar.resolve(strict=True),fonte,antes))
    elif a.teste:print(testar(fonte))
    else:compor(antes,fonte)
