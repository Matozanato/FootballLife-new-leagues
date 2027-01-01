"""Registra intenções por edição e liga as classificações das quatro séries paulistas."""
from pathlib import Path
import shutil

DIR=Path(__file__).resolve().parent


def aplicar_fontes(fonte):
    src=Path(fonte)
    p=src/'brasil_regional.h'
    s=p.read_text('utf8')
    a='static int brreg_defer_grid(uint16_t reg)\n{'
    b='static void brreg_tick(void)\n{'
    c='  br_forro_tick(year, day);'
    if any(s.count(k)!=1 for k in (a,b,c)):raise ValueError('Fonte regional incompatível')
    s=s.replace(a,'static int sp_defer(int year);\n'+a+'\n  if(reg==72)return sp_defer(orc_cal_year());')
    s=s.replace(b,'#include "adesoes.h"\n'+b).replace(c,'  sp_tick(year,day);\n'+c)
    p.write_text(s,'utf8')
    shutil.copyfile(DIR/'adesoes.h',src/'adesoes.h')
    p=src/'brasil_grid.h'
    s=p.read_text('utf8')
    a='  const brgrid_t* plan = 0;'
    if s.count(a)!=1:raise ValueError('Escritor de grade incompatível')
    p.write_text(s.replace(a,'  if(reg==72 && n && (((const uint32_t*)clubs->b)[n-1]>>14)==0x3ffffu)n--;\n'+a),'utf8')


def receita(raw,ano=2028,grupos=None,recorrente=True):
    linhas=raw.decode('utf8').splitlines()
    if grupos is None:
        prefix='xline fl26_swiss_brregional 72 73 2026 '
        l,=[l for l in linhas if l.startswith(prefix)]
        v=list(map(int,l.split()[2:]))
        grupos=[]
        k=8
        for i in range(4):
            n=v[k]
            grupos.append(v[k+1:k+1+n])
            k+=n+1
    ids=[t for g in grupos for t in g]
    if (not 2027<=ano<=2999 or len(grupos)!=4 or min(map(len,grupos))<3 or not 12<=len(ids)<=64
            or len(set(ids))!=len(ids) or any(type(t)!=int or not 0<t<0x3ffff for t in ids)):
        raise ValueError('Intenções, grupos ou edição da Copa Paulista inválidos')
    prefix=f'xline fl26_swiss_sp_adesoes {ano} '
    linha=prefix+str(int(recorrente))+' '+' '.join(f'{g} {t}' for g,lista in enumerate(grupos,1) for t in lista)
    existentes=[i for i,l in enumerate(linhas) if l.startswith(prefix)]
    if existentes:linhas[existentes[0]]=linha
    else:linhas.append(linha)
    i,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    v=list(map(int,linhas[i].split()[2:]))
    k=0;exist=set()
    while k<len(v):
        rid,n=v[k:k+2];exist.add((rid,n));k+=2+n
    for n in (10,14):
        if (72,n) not in exist:
            linhas[i]+=' '+' '.join(map(str,(72,n,*(197+35*j//(n-1) for j in range(n)))))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(linhas)+nl).encode('utf8')

def loader(raw):
    s=raw.decode('utf8')
    if 'fl26_swiss_sp_adesoes = true' in s:return raw
    flag='fl26_swiss_brregional = true,'
    key='            if symbol == "fl26_swiss_brregional" then key ='
    if s.count(flag)!=1 or s.count(key)!=1:raise ValueError('Leitor Sider incompatível')
    s=s.replace(flag,flag+' fl26_swiss_sp_adesoes = true,')
    nl='\r\n' if b'\r\n' in raw else '\n'
    s=s.replace(key,'            if symbol == "fl26_swiss_sp_adesoes" then key = symbol .. ":" .. data[1] end'+nl+key)
    return s.encode('utf8')

def publicar(candidata,anterior,nova):
    """Instala nas duas árvores a DLL composta, as receitas e seus leitores."""
    import ctypes
    from _ctypes import FreeLibrary
    from hashlib import sha256
    import json
    import sys
    sys.path.insert(0,str(DIR.parent/'piramides'))
    from equador import conferir

    candidata,anterior,nova=map(Path,(candidata,anterior,nova))
    pasta=candidata/'SiderAddons/modules'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    mundos=[pasta/'fl26world.txt',candidata/'SiderAddons/livecpk/_FL26Brasil/fl26world.txt']
    alvos=[pasta/'fl26brasil.dll',editor/'fl26brasil.dll']
    loaders=[pasta/'brasil_config.lua',editor/'brasil_config.lua']
    backups={p:p.read_bytes() for p in (*mundos,*alvos,*loaders)}
    for x,y in (mundos,alvos,loaders):
        if backups[x]!=backups[y]:raise ValueError(f'As duas cópias de {x.name} divergem')
    de,para=[json.loads((d/'resultado.json').read_text('utf8')) for d in (anterior,nova)]
    if (not para.get('ligacao_d_c') or de.get('join',{}).get('sha256')!=para.get('join',{}).get('sha256')):
        raise ValueError('Confirme a composição da AUF e os dois hashes do join entre as versões')
    for p in (pasta/'fl26join.dll',editor/'fl26join.dll'):
        if sha256(p.read_bytes()).hexdigest()!=para['join']['sha256']:raise ValueError('Join prévio incompatível')
    lib=nova/'brasil/fl26brasil.dll'
    dll=lib.read_bytes()
    if sha256(dll).hexdigest()!=para['sha256'] or sha256(backups[alvos[0]]).hexdigest() not in (de['sha256'],para['sha256']):
        raise ValueError('A DLL de origem ou destino diverge do recibo da composição')
    txt=receita(backups[mundos[0]])
    lua=loader(backups[loaders[0]])
    if txt!=receita(txt) or lua!=loader(lua):raise ValueError('A montagem em duplicata gera diferenças')
    controles=conferir(lib,txt)
    native=ctypes.CDLL(str(lib.resolve()))
    try:
        reg=native.fl26_swiss_sp_adesoes
        reg.argtypes=[ctypes.POINTER(ctypes.c_uint32),ctypes.c_int]
        for l in txt.decode('utf8').splitlines():
            if l.startswith('xline fl26_swiss_sp_adesoes '):
                dados=list(map(int,l.split()[2:]))
                array=(ctypes.c_uint32*len(dados))(*dados)
                if reg(array,len(dados))!=(len(dados)-2)//2:raise ValueError('A DLL recusou as adesões de '+str(dados[0]))
                controles['adesoes_'+str(dados[0])]=(len(dados)-2)//2
    finally:
        FreeLibrary(native._handle)
    arquivos={**dict.fromkeys(mundos,txt),**dict.fromkeys(loaders,lua),**dict.fromkeys(alvos,dll)}
    escritos=gravar(arquivos,backups)
    return {'sha256_receita':sha256(txt).hexdigest(),'sha256_loader':sha256(lua).hexdigest(),
            'sha256_modulo':para['sha256'],'controles':controles,'arquivos_gravados':len(escritos)}

def gravar(arquivos,backups):
    import os
    import tempfile
    temps={}
    escritos=[]
    try:
        for p,buf in arquivos.items():
            if backups[p]==buf:continue
            p.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
                temps[p]=Path(f.name)
                f.write(buf)
                f.flush()
                os.fsync(f.fileno())
        for p,tmp in temps.items():
            if backups[p] is None:
                tmp.rename(p)
            else:
                if p.read_bytes()!=backups[p]:raise ValueError('Alteração concorrente em '+str(p))
                tmp.replace(p)
            escritos.append(p)
        if any(p.read_bytes()!=b for p,b in arquivos.items()):raise OSError('A releitura da candidata diverge')
    except (OSError,ValueError):
        for p in reversed(escritos):
            if backups[p] is None:
                p.unlink()
                continue
            with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
                restore=Path(f.name)
                f.write(backups[p])
            try:restore.replace(p)
            finally:restore.unlink(missing_ok=True)
        raise
    finally:
        for tmp in temps.values():tmp.unlink(missing_ok=True)
    return escritos

if __name__=='__main__':
    import argparse
    import json
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('candidata','anterior','nova'):p.add_argument(k,type=Path)
    print(json.dumps(publicar(**vars(p.parse_args())),indent=2))
