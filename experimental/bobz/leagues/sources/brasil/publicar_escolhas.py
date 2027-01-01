"""Publica a composição do join e os dois leitores de escolhas opcionais de edição."""
import argparse
import ctypes
from _ctypes import FreeLibrary
from hashlib import sha256
import json
from pathlib import Path
import sys

from adesao_paulista import gravar
from escolha import loader as escolha_paulista
from desempate import loader as desempate
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ordem2'/'uruguai'))
from licencas_auf import loader as licencas_auf


def publicar(candidata, anterior, nova):
    candidata,anterior,nova=map(Path,(candidata,anterior,nova))
    pastas=(candidata/'SiderAddons/modules',candidata/'FL26 Mod Studio/pack/modules')
    alvos=[p/'fl26join.dll' for p in pastas]
    leitores=[p/'brasil_config.lua' for p in pastas]
    backups={p:p.read_bytes() for p in alvos+leitores}
    for x,y in (alvos,leitores):
        if backups[x]!=backups[y]:raise ValueError(f'As cópias de {x.name} divergem')
    hashes=[json.loads((p/'resultado.json').read_text('utf8'))['join']['sha256'] for p in (anterior,nova)]
    modulo=nova/'join/fl26join.dll'
    dados=modulo.read_bytes()
    if sha256(dados).hexdigest()!=hashes[1] or sha256(backups[alvos[0]]).hexdigest() not in hashes:
        raise ValueError('A DLL de origem ou destino diverge dos recibos')
    lua=desempate(escolha_paulista(licencas_auf(backups[leitores[0]])))
    if lua!=desempate(escolha_paulista(licencas_auf(lua))):raise ValueError('Leitor não idempotente')
    if b'fl26_swiss_sp_adesoes = true' not in lua:raise ValueError('Publique previamente as adesões paulistas')
    lib=ctypes.CDLL(str(modulo.resolve()))
    try:
        for nome,valores,n in [
            ('fl26_join_sp_escolha',[2031,201,202,202,201,203,204],4),
            ('fl26_join_sp_escolha',[2031,201,201,201,202],0),
            ('fl26_join_auf_licencas',[2031,201,202],1),
            ('fl26_join_auf_licencas',[2031,201,201],0),
        ]:
            f=getattr(lib,nome)
            f.argtypes=[ctypes.POINTER(ctypes.c_uint32),ctypes.c_int]
            v=(ctypes.c_uint32*len(valores))(*valores)
            if f(v,len(valores))!=n:raise ValueError('Contrato do registrador incompatível '+nome)
    finally:FreeLibrary(lib._handle)
    arquivos={**dict.fromkeys(alvos,dados),**dict.fromkeys(leitores,lua)}
    escritos=gravar(arquivos,backups)
    return {'sha256_join':hashes[1],'sha256_leitor':sha256(lua).hexdigest(),'arquivos_gravados':len(escritos)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('candidata','anterior','nova'):p.add_argument(k,type=Path)
    print(json.dumps(publicar(**vars(p.parse_args())),indent=2))
