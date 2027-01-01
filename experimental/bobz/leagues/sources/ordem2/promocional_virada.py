"""Aplica a virada C–Promocional aos campos que a carreira já fechou."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from promocional_integrar import CAMPO, DIR, PROJECT, RIDS, ZIG, check, conferir, gravar, validate


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'promocional_join.h',saida)
    p=saida/'fl26join.c';s=p.read_text('utf8')
    for a,b,n in (
        ('asc_ec_moved, apf_bc_moved;','asc_ec_moved, apf_bc_moved, pa_moved;',1),
        ('  if (apf_bc_moved &&','  if (pa_moved && (id==56320 || id==63000 || id==63001)) return 1;\n  if (apf_bc_moved &&',1),
        ('#include "campos_seriados.h"','#include "campos_seriados.h"\n#include "promocional_join.h"',1),
        ('apf_bc_moved=0;','apf_bc_moved=0;pa_moved=0;',2),
        ('asc_ec_exchange();apf_bc_exchange();','asc_ec_exchange();apf_bc_exchange();pa_exchange();',1),
    ):
        check(s.count(a)==n,'Encadeamento do Promocional divergente '+a);s=s.replace(a,b)
    p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26join.dll','fl26join.c','-lkernel32'],
                   cwd=saida,check=True)


def grade_circular(rid,campo):
    n=len(campo);anel=[*campo,*([0] if n%2 else [])];ida=[]
    r=len(anel)-1
    for i in range(1,r+1):
        for p in range(len(anel)//2):
            a,b=anel[p],anel[r-p]
            if a and b: ida.append((i,a,b) if (i+p)%2 else (i,b,a))
        anel.insert(1,anel.pop())
    jogos=ida+[(i+r,b,a) for i,a,b in ida]
    return [rid,0x300|n|(0x400 if n%2 else 0),2*r,len(jogos),*(v for p in jogos for v in p)]


def grades():
    return (grade_circular(r,b[:7]) for r,b in zip(RIDS,CAMPO))


def testar(join,fonte):
    with TemporaryDirectory(dir=join.parent) as t:
        exe=Path(t)/'virada.exe';mandos=Path(t)/'mandos.exe'
        subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-I',join,
                        DIR/'test_promocional_join.c','-o',exe],check=True)
        subprocess.run([exe],check=True)
        subprocess.run([ZIG,'cc','-O2','-I',fonte,DIR/'prova_peru.c','-o',mandos],check=True)
        for g in grades():
            subprocess.run([mandos,str(g[0])],input=' '.join(map(str,g)),text=True,check=True)


def publicar(candidata,antes,join,fonte):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil'
    cfg=(s/'modules/fl26world.txt',m/'fl26world.txt');raw=cfg[0].read_bytes()
    n='fl26join.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(raw==cfg[1].read_bytes() and all(p.read_bytes()==(antes/n).read_bytes() for p in dll) and
          (s/'modules/fl26brasil.dll').read_bytes()==(fonte/'fl26brasil.dll').read_bytes(),'Composição anterior divergente')
    nl='\r\n' if b'\r\n' in raw else '\n'
    ls=['xline fl26_swiss_brgrid '+' '.join(map(str,g)) for g in grades()]
    check(not any(l.encode() in raw for l in ls),'Grades de redução já presentes')
    novo=raw+(nl.join(ls)+nl).encode()
    controles=conferir(fonte/'fl26brasil.dll',novo)
    with TemporaryDirectory(dir=join.parent) as tmp:
        p=Path(tmp);(p/'fl26world.txt').write_bytes(novo);validate(m,p)
    testar(join,fonte)
    dados=dict.fromkeys(cfg,novo);dados.update(dict.fromkeys(dll,(join/n).read_bytes()))
    rel={'rids':[56320,63000,63001],'fonte_join':str(join.relative_to(PROJECT)),
         'controles':controles,'simulacoes':['Permanência do Argentino: um acesso e uma desfiliação','Acesso do Glew: dois acessos com troca pela repescagem'],
         'limites':['O perdedor da repescagem da C entra provisoriamente no grupo do promovido caso essa hipótese ocorra.',
                    'Aberturas que reduziriam uma zona a seis dependem dos novos convites. A suspensão não implica readmissão automática.'],
         'sha256':{str(p.relative_to(candidata)):sha256(x).hexdigest() for p,x in dados.items()}}
    dados[candidata/'Conferencia/ordem2/virada-promocional-argentina.json']=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('antes','join'):p.add_argument(n,type=Path)
    p.add_argument('--publicar',nargs=2,type=Path);p.add_argument('--teste',type=Path)
    a=p.parse_args();ant=a.antes.resolve();join=a.join.resolve()
    if a.publicar: print(publicar(a.publicar[0].resolve(strict=True),ant,join,a.publicar[1].resolve(strict=True)))
    elif a.teste: testar(join,a.teste.resolve(strict=True))
    else: compor(ant,join)
