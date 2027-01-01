"""Aplica a troca conjunta entre a LPF e as duas zonas da Primera Nacional."""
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
from liga_profesional import DIR


def testar(fonte):
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        exe=Path(tmp)/'troca.exe'
        subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-I',fonte,
                        DIR/'test_lpf_join.c','-o',exe],check=True)
        subprocess.run([exe],check=True,cwd=tmp)
    print('Virada LPF: dois cenários de zona, 30/18/18, IDs preservados e troca incompleta rejeitada')


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'liga_profesional_join.h',saida)
    p=saida/'fl26join.c';s=p.read_text('utf8')
    for a,b in (
        ('static int simon_moved, colombia_moved;','static int simon_moved, colombia_moved, lpf_moved;'),
        ('  if (colombia_moved &&','  if (lpf_moved && (id==30 || id==333 || id==334)) return 1;\n  if (colombia_moved &&'),
        ('#include "colombia_ascenso_join.h"','#include "colombia_ascenso_join.h"\n#include "liga_profesional_join.h"'),
        ('    int uruguai=p->up==227',
         '    if (p->up==30 && (p->low==333 || p->low==334)) {\n'
         '      HMODULE layer=GetModuleHandleA("fl26brasil.dll");\n'
         '      if (layer && GetProcAddress(layer,"fl26_swiss_lpf_descensos")) continue;\n    }\n'
         '    int uruguai=p->up==227'),
        ('  if ((nalone || (newyear && g_nrg))','  if (newyear) lpf_exchange();\n  if ((nalone || (newyear && g_nrg))'),
    ):
        check(s.count(a)==1,'Ponto da virada argentina divergente '+a)
        s=s.replace(a,b)
    check(s.count('colombia_moved=0;')==2,'Ponto de reinício da virada divergente')
    p.write_text(s.replace('colombia_moved=0;','colombia_moved=0;lpf_moved=0;'),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26join.dll',
                    'fl26join.c','-lkernel32'],cwd=saida,check=True)


def publicar(candidata,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    conf=candidata/'Conferencia/ordem2'
    check(all((conf/n).is_file() for n in ('liga-profesional.json','primera-nacional.json')),
          'Instalações da LPF e da Primera Nacional precisam estar confirmadas')
    n='fl26join.dll';m=candidata/'SiderAddons/modules'
    dll=(m/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),'Composição Join anterior divergente')
    testar(fonte)
    dados=dict.fromkeys(dll,(fonte/n).read_bytes())
    rel={'rids':[30,333,334],'tamanhos':[30,18,18],'trocas':2,
         'cenarios':['Dois classificados de zonas diferentes','Dois classificados da mesma zona',
                     'Direito de acesso ausente, sem gravação','Repetição da mesma virada'],
         'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}}
    p=conf/'virada-liga-profesional.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path)
    p.add_argument('--publicar',type=Path);p.add_argument('--teste',action='store_true')
    a=p.parse_args()
    if a.teste:testar(a.saida.resolve(strict=True))
    elif a.publicar:print(publicar(a.publicar.resolve(strict=True),a.saida,a.anterior))
    else:compor(a.anterior,a.saida)
