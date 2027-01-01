"""Reproduz o chain oficial antes de ligar a classificação anual chilena."""
import os
from pathlib import Path
import shutil
import subprocess

from pacena import DIR,PROJECT,sha

ORIGEM='7788976f852cedd11ec516a9b0d607be9639099b7edb67a536b5e59c04e3febc'
ZIG16=PROJECT/'.work/ordem2-seis/zig-0.16.0/ziglang/zig.exe'


def construir(destino,zig=ZIG16):
    fonte=destino/'chain';fonte.mkdir()
    for nome in ('fl26chain.c','fl26layout.h'):
        shutil.copyfile(PROJECT/'.work/exp-172/tools/native'/nome,fonte/nome)
    dll=fonte/'fl26chain.dll'
    env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(PROJECT/'.work/ordem2-seis/chain-origem-16/cache'))
    args=[zig,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',dll.name,'fl26chain.c','-lkernel32']
    subprocess.run(args,cwd=fonte,check=True,env=env)
    if sha(dll.read_bytes())!=ORIGEM:raise ValueError('O chain de controle não reproduziu a Ordem 1')
    p=fonte/'fl26chain.c';s=p.read_text('utf8')
    for name in ('ascenso_chain.h','ascenso_chain_movimentos.h'):
        shutil.copyfile(DIR/name,fonte/name)
    for nome in ('standings','quiet_standings'):
        a=f'static int {nome}(void* ctx, uint16_t id, uint32_t* out)\n{{'
        if s.count(a)!=1:raise ValueError(nome)
        s=s.replace(a,('#include "ascenso_chain.h"\n' if nome=='standings' else '')+a+
                    '\n  int ch=ch_chain_order(id,out);if(ch>=0)return ch;')
    a='    uint32_t w = poff_decide(mt, cap, p->ko, ent, p->ne, why, sizeof why);'
    b='    if (!p->w || p->used || same_club(p->w, p->c)) continue;'
    c='static void poff_post(void)\n{'
    if any(s.count(k)!=1 for k in (a,b,c)):raise ValueError('Consumidor de acesso divergente')
    target='p->ko==720 && p->low==338 && p->up==67 && p->ne==7'
    s=s.replace(a,'    if ('+target+') {\n      uint32_t w=ch_chain_winner();\n'
        '      if(w && in_list(ent,p->ne,w))p->w=w;\n      continue;\n    }\n'+a)
    s=s.replace(c,'#include "ascenso_chain_movimentos.h"\n'+c)
    p.write_text(s.replace(b,'    if ('+target+') { ch_chain_apply(p,blk);continue; }\n'+b),'utf8')
    subprocess.run(args,cwd=fonte,check=True,env=env)
    return {'origem':ORIGEM,'dll':str(dll),'sha256':sha(dll.read_bytes())}
