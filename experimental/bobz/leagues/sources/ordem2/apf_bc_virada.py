"""Liga a promoção da Primera C e o promedio da B metropolitana."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from abertura import PROJECT, check
from apf_inferiores import EDICAO
from caliente_integrar import ZIG
from caliente_publicar import gravar

DIR=Path(__file__).resolve().parent


def historia():
    rows=[]
    for t,_,pj,a,b,c in EDICAO['b']['promedios']:
        ga,gb=(34 if a else 0),(34 if b else 0)
        check(ga+gb+32==pj,'Denominador histórico metropolitano divergente')
        rows.append((t,a,ga,b,gb,c,32))
    return 'static const uint32_t apf_b_oficial[17][7]={\n'+'\n'.join(
        '  {'+','.join(map(str,row))+'},' for row in rows)+'\n};\n'


def compor(antes,alvo,join,novo_join):
    for a,b in ((antes,alvo),(join,novo_join)):
        shutil.copytree(a,b,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'apf_bc_runtime.h',alvo)
    shutil.copy2(DIR/'apf_bc_join.h',novo_join)
    (alvo/'apf_bc_historico.h').write_text(historia(),'utf8')
    for p,mudancas in (
        (alvo/'brasil_regional.h',[
            ('#include "apf_nacional_b_runtime.h"','#include "apf_nacional_b_runtime.h"\n#include "apf_bc_runtime.h"',1),
            ('  apf_nb_tick(year,day);','  apf_nb_tick(year,day);\n  apf_bc_tick(year,day);',1)]),
        (novo_join/'fl26join.c',[
            ('lpf_moved, asc_ec_moved;','lpf_moved, asc_ec_moved, apf_bc_moved;',1),
            ('  if (asc_ec_moved && (id==341','  if (apf_bc_moved && (id==343 || id==62464)) return 1;\n  if (asc_ec_moved && (id==341',1),
            ('#include "ascenso_ec_join.h"','#include "ascenso_ec_join.h"\n#include "apf_bc_join.h"',1),
            ('lpf_moved=0;asc_ec_moved=0;','lpf_moved=0;asc_ec_moved=0;apf_bc_moved=0;',2),
            ('{colombia_exchange();asc_ec_exchange();}','{colombia_exchange();asc_ec_exchange();apf_bc_exchange();}',1)]),
    ):
        s=p.read_text('utf8')
        for a,b,n in mudancas:
            check(s.count(a)==n,'Composição da Primera B–C divergente '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
    for p,n in ((alvo,'fl26brasil'),(novo_join,'fl26join')):
        orig='fl26swiss' if n=='fl26brasil' else n
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',n+'.dll',
                        orig+'.c','-lkernel32'],cwd=p,check=True)


def publicar(d,antes,alvo,join,novo_join):
    check(d.parent==PROJECT/'entregas' and d.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    dados={}
    for n,a,b in [('fl26brasil.dll',antes,alvo),('fl26join.dll',join,novo_join)]:
        ps=(d/'SiderAddons/modules'/n,d/'FL26 Mod Studio/pack/modules'/n)
        check(all(p.read_bytes()==(a/n).read_bytes() for p in ps),'DLL de origem divergente '+n)
        dados.update(dict.fromkeys(ps,(b/n).read_bytes()))
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_apf_bc.py',alvo,novo_join],text=True,
                         encoding='utf8',capture_output=True,check=True)
    rel={'rids':[343,62464],'teste':teste.stdout.splitlines(),'sha256':{str(p.relative_to(d)):sha256(v).hexdigest() for p,v in dados.items()},
         'limites':['Empate no corte do promedio aguarda a decisão da APF. O motor guarda os dois fechamentos anteriores após jogar a edição.',
                    'A suspensão de um clube da Primera C e a sua readmissão anual ainda exigem integração.']}
    dados[d/'Conferencia/ordem2/virada-paraguai-b-c.json']=(json.dumps(rel,indent=2,ensure_ascii=False)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('antes','alvo','join','novo_join'):p.add_argument(n,type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args();caminhos=(a.antes.resolve(),a.alvo.resolve(),a.join.resolve(),a.novo_join.resolve())
    if a.publicar:print(publicar(a.publicar.resolve(strict=True),*caminhos))
    else:compor(*caminhos)
