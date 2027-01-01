"""Testa o leitor Lua e o seeder de carreira com a inscrição que o editor gravou."""
import argparse
from ctypes import POINTER, WinDLL, c_int, c_uint32
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib

from auditar import PROJECT,DIR,table_dir
from campos_seriados import loader
from pacena import ZIG


def configurar(banco, leitor, linhas):
    sys.path.insert(0,str(PROJECT/'.work/ordem2-brasil/lua_vm'))
    from lupa.luajit21 import LuaRuntime
    lua=LuaRuntime(encoding=None)
    z=lua.table()
    z[b'unpack']=lambda raw:zlib.decompress(raw[16:])
    lua.globals()[b'zlib']=z
    raw=loader(leitor.read_bytes())
    assert loader(raw)==raw
    mod=lua.execute(raw)
    parse=lua.eval(b'function(m,s) return m.parse(s:gmatch("[^\\r\\n]+")) end')
    db=table_dir(banco)
    entradas=(db/'CompetitionEntry.bin').read_bytes()
    regs=(db/'CompetitionRegulation.bin').read_bytes()
    def ler(texto):
        cfg=parse(mod,texto)
        mod[b'campos_seriados'](cfg,entradas,regs)
        return cfg
    return ler(linhas),ler


def testar_carga(join,banco,leitor,swiss=None):
    cfg,_=configurar(banco,leitor,(banco/'fl26world.txt').read_bytes())
    blocos=0
    modulos=[(join/'fl26join.dll',cfg[b'join'])]
    if swiss:
        modulos.append((swiss,cfg[b'swiss']))
    for caminho,chamadas in modulos:
        dll=WinDLL(str(caminho.resolve()))
        for i in range(1,len(chamadas)+1):
            chamada=chamadas[i]
            nome=chamada[1].decode('ascii')
            valores=chamada[2]
            v=[valores[j] for j in range(1,len(valores)+1)]
            fn=getattr(dll,nome)
            fn.argtypes=(POINTER(c_uint32),c_int);fn.restype=c_int
            dados=(c_uint32*max(len(v),1))(*v)
            status=fn(dados,len(v))
            if nome=='fl26_join_field_block':
                blocos+=1
                assert status==v[4],f'Bloco {blocos}, CID {v[0]}, RID {v[2]}: inscrição recusada'
            else:
                assert status>0,f'{nome} recusou a configuração {v[:5]}'
    assert blocos==len(cfg[b'fieldblocks'])>64
    return blocos


def testar(join, banco, blocos, leitor):
    linhas='\n'.join('fieldblock '+' '.join(map(str,v)) for v in blocos).encode()
    cfg,ler=configurar(banco,leitor,linhas)
    vetores=[]
    for k in range(1,len(blocos)+1):
        fun,v=cfg[b'join'][k][1],cfg[b'join'][k][2]
        assert fun==b'fl26_join_field_block'
        vec=[v[j] for j in range(1,len(v)+1)]
        assert vec[:6]==blocos[k-1]
        vetores.append(vec)
    primeiro=linhas.splitlines()[0]
    if len(blocos)==1:
        incompleto=primeiro.rsplit(b' ',1)[0]+b' '+str(blocos[0][5]+1).encode()
    else:
        incompleto=b'\n'.join(linhas.splitlines()[1:])
    for invalido in (linhas+b'\n'+primeiro,incompleto):
        try:ler(invalido)
        except Exception:pass
        else:raise AssertionError('Aceitou corte repetido ou incompleto')
    with tempfile.TemporaryDirectory(dir=join.parent) as tmp:
        pasta=Path(tmp);h=(join/'campos_seriados.h').read_text('utf8')
        a=h.index('static void field_store(');b=h.index('static int field_open(',a)
        (pasta/'field_replay.h').write_text(h[:a]+'#define field_store fixture_store\n'+h[b:],'utf8')
        exe=pasta/'campo.exe'
        subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',pasta,
                        DIR/'test_campos_seriados.c','-o',exe],check=True)
        entrada=' '.join(str(n) for v in vetores for n in [len(v),*v])+' 0'
        subprocess.run([exe],input=entrada,text=True,check=True)
    return vetores


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('join','banco','leitor'):parser.add_argument(k,type=Path)
    parser.add_argument('--carga',action='store_true')
    parser.add_argument('--swiss',type=Path)
    args=parser.parse_args()
    if args.carga:
        print(f'{testar_carga(args.join,args.banco,args.leitor,args.swiss)} blocos aceitos na mesma carga.')
        sys.exit(0)
    rel=json.loads((args.banco/'regional.json').read_text('utf8'))
    cortes=[];pos=1;total=sum(len(b['inscritos']) for b in rel['blocos'])
    for b in rel['blocos']:
        n=len(b['inscritos']);cortes.append([rel['cid'],2026,b['rid'],pos,n,total]);pos+=n
    vetores=testar(args.join,args.banco,cortes,args.leitor)
    assert [v[6:] for v in vetores]==[b['inscritos'] for b in rel['blocos']]
