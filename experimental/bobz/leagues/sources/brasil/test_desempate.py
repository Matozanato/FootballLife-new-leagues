"""Exercita o leitor portátil completo em LuaJIT 2.1, fora do jogo."""
import argparse
from pathlib import Path
import sys
from desempate import loader

def conferir(arquivo, instalado=False):
    from lupa.luajit21 import LuaRuntime
    original=arquivo.read_bytes()
    raw=loader(original)
    if instalado:
        assert raw==original,'O callback de desempate não está instalado no leitor'
    assert loader(raw)==raw
    lua=LuaRuntime()
    mod=lua.execute(raw)
    fn=mod.desempate_regional
    consultas=[(1017,51,None,1),(1017,51,0,1)]
    for fase in (52,53):
        consultas.extend(((1017,fase,1,0),(1017,fase,2,1),(1017,fase,None,None)))
    for fase in (50,51,52,53):
        consultas.extend(((73,fase,1,0),(73,fase,2,1),(73,fase,None,None)))
    consultas.extend(((1017,50,2,None),(73,49,2,None),(72,51,2,None),
                      (1020,52,1,None),(74,53,2,None),(73,None,1,None)))
    for rid,fase,turno,pen in consultas:
        ctx=lua.table(tournament_id=rid,match_info=fase,match_leg=turno)
        opt=lua.table(difficulty=6,extra_time=1,penalties=0,substitutions=5)
        saida=fn(ctx,opt)
        if pen is None:
            assert saida is None and opt.extra_time==1 and opt.penalties==0
        else:
            assert saida.extra_time==0 and saida.penalties==pen and saida.difficulty==6 and saida.substitutions==5
            assert fn(ctx,saida) is None
    return len(consultas)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('leitor',type=Path);p.add_argument('--bibliotecas',type=Path)
    p.add_argument('--instalado',action='store_true')
    a=p.parse_args()
    if a.bibliotecas:sys.path.insert(0,str(a.bibliotecas))
    print('Contextos Sider validados em LuaJIT:',conferir(a.leitor,a.instalado))
