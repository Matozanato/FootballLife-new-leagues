"""Inscreve a repescagem de 2026 e os mata-matas de acesso da Liga FUTVE 2."""
import argparse
import ctypes
from pathlib import Path
import struct
import sys
import tempfile
from futve2 import DIR,DADOS,ordinal
from integrar_piramides import ORIGEM,PROJECT,campo,check,cid,index,serializar,table_dir
from reducido import EditorModules

FINAL=1370
NOME='Liga FUTVE 2 - Fase Final'


def regra(ano):
    w,e=DADOS['ocidental'],DADOS['oriental']
    inicio=ordinal('2026-02-21')
    copa=[346,FINAL,ano,2,inicio,242 if ano==2026 else 256,2,4 if ano==2026 else 3,len(w),*w,len(e),*e]
    if ano==2026:
        copa.extend((ordinal('2026-10-28'),0,1,5,0x104))
    rodadas=[
        ('2026-11-01','2026-11-08',[(2,0x103),(0x101,4),(0x102,3),(1,0x8001 if ano==2026 else 0x104)]),
        ('2026-11-15','2026-11-22',[(0x8001,0x8002),(0x8004,0x8003)]),
        ('2026-11-28','2026-12-06',[(0x8001,0x8002)]),
    ]
    for ida,volta,pares in rodadas:
        copa.extend((ordinal(ida),ordinal(volta),0x1000|len(pares)))
        copa.extend(t for par in pares for t in par)
    return copa


def aplicar(alvo):
    alvo=alvo.resolve(strict=True)
    check(alvo.is_relative_to(PROJECT/'.work') or alvo.parent==PROJECT/'entregas' and alvo.name.startswith('Ordem 2'),
          'Selecione uma candidata da Ordem 2')
    mod=alvo/'SiderAddons/modules'
    world=alvo/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(world);reg=db/'CompetitionRegulation.bin'
    regs=index(reg,'CompetitionRegulation')
    check(regs[346][11]&63==17 and cid(regs[346],8,2320)==339 and
          len(campo(list(index(db/'CompetitionEntry.bin','CompetitionEntry').values()),339)[1])==17,'Instale o passe dos 17 inscritos')
    receitas=[mod/'fl26world.txt',world/'fl26world.txt'];raw=receitas[0].read_bytes()
    check(raw==receitas[1].read_bytes(),'Receitas divergentes')
    linhas=raw.decode().splitlines(); adicionais=[]
    stage=ctypes.CDLL(str(mod/'fl26brasil.dll'))
    for ano in (2026,2027):
        spec=regra(ano)
        check(stage.fl26_swiss_brregional((ctypes.c_uint32*len(spec))(*spec),len(spec))==spec[7],'Regulamento FUTVE 2 recusado')
        adicionais.append('xline fl26_swiss_brregional '+' '.join(map(str,spec)))
    proprias=[l for l in linhas if l.startswith('xline fl26_swiss_brregional 346 ')]
    check(proprias in ([],adicionais),'Outra edição ocupa o RID 346')
    if not proprias:linhas.extend(adicionais)
    for prefixo,linha in [('lphase 346 1370 ','lphase 346 1370 2'),('lpname 1370 ','lpname 1370 Fase Final')]:
        existentes=[l for l in linhas if l.startswith(prefixo)]
        check(existentes in ([],[linha]),'Conflito em '+prefixo)
        if not existentes:linhas.append(linha)
    sep='\r\n' if b'\r\n' in raw else '\n'
    texto=(sep.join(linhas)+sep).encode()
    r=bytearray(regs[720])
    check(r[9]==3 and r[11]&63==4,'Modelo de mata-mata divergente')
    struct.pack_into('<H',r,2,FINAL)
    r[8],r[2320]=339&255,339>>8
    r[11]=r[11]&0xc0|8
    flags=struct.unpack_from('<I',r,16)[0]
    struct.pack_into('<I',r,16,(flags & ~((1<<24)|(1<<25))) | (1<<27))
    loader=EditorModules(ORIGEM/'FL26 Mod Studio/FL26ModStudio.exe');sys.meta_path.insert(0,loader)
    try:
        import mkleague as mk
        mk.put_names(r,0,NOME)
        for lang in range(20):
            offset=mk.name_at(lang)
            check(r[offset:offset+mk.NAME_SLOT].split(b'\0')[0]==NOME.encode(),'Nome incompleto')
    finally:sys.meta_path.remove(loader)
    # O último slot de idioma inclui o byte reservado de CID largo do Mod Studio.
    r[2320]=339>>8
    check(cid(r,8,2320)==339 and r[1170:1202]==regs[720][1170:1202] and (FINAL not in regs or regs[FINAL]==r),'RID ocupado ou metadados alterados')
    regs[FINAL]=r
    anteriores={}
    try:
        for p,b in [(reg,serializar(reg,[regs[k] for k in sorted(regs)])),*((q,texto) for q in receitas)]:
            anterior=p.read_bytes()
            if b==anterior:continue
            anteriores[p]=anterior
            with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
                tmp=Path(f.name);f.write(b)
            try:tmp.replace(p)
            finally:tmp.unlink(missing_ok=True)
    except Exception:
        for p,b in anteriores.items():p.write_bytes(b)
        raise


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path)
    aplicar(p.parse_args().candidata)
