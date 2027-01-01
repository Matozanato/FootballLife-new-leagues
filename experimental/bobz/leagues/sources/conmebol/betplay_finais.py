"""Liga BetPlay DIMAYOR. Classificação da Liga I e quadrangulares da Liga II em uma candidata de desenvolvimento."""
import argparse
import ctypes
from _ctypes import FreeLibrary
import json
from pathlib import Path
import struct
import sys
import tempfile
from betplay import DADOS as LIGA, ordinal
from futve import DIR, mesclar_grade, validar_dll
from integrar_piramides import ORIGEM,PROJECT,campo,check,cid,index,serializar,table_dir
from reducido import EditorModules
from brasil.adesao_paulista import gravar

HIST=json.loads((DIR/'betplay_finais_2026.json').read_bytes())
GRUPO=1193
NOME='Liga BetPlay DIMAYOR II - Cuadrangulares'


def configuracao(inscritos):
    grupos=HIST['grupos_II']
    check({t for g in grupos for t in g}=={l[0] for l in LIGA['A2']['tabela'][:8]},'Inscrição publicada dos grupos divergente')
    grade=[GRUPO,0x200|8,6,24]
    dias=[GRUPO,6,*(ordinal(s) for s in ('2026-11-20','2026-11-24','2026-11-27','2026-12-01','2026-12-05','2026-12-09'))]
    desvios=[];pares=[]
    for n,d,h,v,x,y in HIST['cuadrangulares']:
        pares.append((h,v))
        check(any({h,v}<=set(g) for g in grupos),'Clubes de quadrangulares diferentes')
        grade.extend((n,h,v))
        if d and ordinal(d)!=dias[1+n]:desvios.extend((GRUPO,h,v,dias[1+n],ordinal(d)))
    check(set(pares)=={(a,b) for g in grupos for a in g for b in g if a!=b} and len(pares)==24,'Confrontos dos grupos divergentes')
    for r in range(1,7):
        check(len({t for n,d,h,a,x,y in HIST['cuadrangulares'] if n==r for t in (h,a)})==8,'Rodada incompleta')
    a=[168,160,2026,2,ordinal('2026-01-16'),190,1,3,20,*inscritos]
    for ida,volta,refs in [('2026-05-09','2026-05-12',list(range(1,9))),
                           ('2026-05-16','2026-05-23',[0x8001,0x8002,0x8003,0x8004]),
                           ('2026-06-02','2026-06-08',[0x8001,0x8002])]:
        a.extend((ordinal(ida),ordinal(volta),0x1000|len(refs)//2,*refs))
    b=[GRUPO,161,2026,1,dias[2],24,2,1,4,*grupos[0],4,*grupos[1],
       ordinal('2026-12-13'),ordinal('2026-12-16'),1,1,0x101]
    return grade,dias,desvios,a,b


def aplicar(alvo,modulo=None):
    alvo=alvo.resolve(strict=True)
    check(alvo.is_relative_to(PROJECT/'.work') or alvo.parent==PROJECT/'entregas' and alvo.name.startswith('Ordem 2'),
          'Selecione uma candidata de desenvolvimento')
    mod=alvo/'SiderAddons/modules';mundo=alvo/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo);path=db/'CompetitionRegulation.bin'
    regs=index(path,'CompetitionRegulation')
    for r,kind,n in [(168,4,20),(169,4,20),(160,3,8),(161,3,8)]:
        check(cid(regs[r],8,2320)==122 and regs[r][9]==kind and regs[r][11]&63==n,'Regulamento DIMAYOR de origem divergente')
    ids=campo(list(index(db/'CompetitionEntry.bin','CompetitionEntry').values()),122)[1]
    grade,dias,ajustes,a,b=configuracao(ids)
    reg=bytearray(regs[169]);struct.pack_into('<H',reg,2,GRUPO)
    reg[11]=reg[11]&0xc0|8
    loader=EditorModules(ORIGEM/'FL26 Mod Studio/FL26ModStudio.exe');sys.meta_path.insert(0,loader)
    try:
        import mkleague as mk
        mk.put_names(reg,0,NOME)
    finally:sys.meta_path.remove(loader)
    reg[2320]=regs[169][2320]
    check(reg[1170:1202]==regs[169][1170:1202] and (GRUPO not in regs or regs[GRUPO]==reg),'Metadados ou RID 1193 ocupados')
    regs[GRUPO]=reg
    receitas=[mod/'fl26world.txt',mundo/'fl26world.txt']
    raw=receitas[0].read_bytes();check(raw==receitas[1].read_bytes(),'Receitas divergentes')
    raw=mesclar_grade(raw,GRUPO,grade,dias,ajustes)
    linhas=raw.decode().splitlines()
    for pref in ('xline fl26_swiss_rshape ','jline fl26_join_rshape '):
        pos,=[i for i,l in enumerate(linhas) if l.startswith(pref)]
        valores=list(map(int,linhas[pos][len(pref):].split()))
        check(len(valores)%4==0,'Diretiva rshape truncada')
        formas=[valores[i:i+4] for i in range(0,len(valores),4)]
        anteriores=[v for v in formas if v[0]==GRUPO]
        atual=[GRUPO,2026,8,2]
        check(anteriores in ([],[atual]),'Formato dos quadrangulares ocupado')
        if not anteriores:
            check(len(formas)<8,'Capacidade de rshape esgotada')
            linhas[pos]+=' '+' '.join(map(str,atual))
    for prefixo,linha in [('lphase 168 160 ','lphase 168 160 2'),('lphase 169 1193 ','lphase 169 1193 2'),
                          ('lphase 1193 161 ','lphase 1193 161 2'),('lpname 1193 ','lpname 1193 Cuadrangulares Semifinales')]:
        ori=[l for l in linhas if l.startswith(prefixo)]
        check(ori in ([],[linha]),'Fase colombiana ocupada')
        if not ori:linhas.append(linha)
    binario=(modulo or mod/'fl26brasil.dll').resolve(strict=True)
    dll=ctypes.CDLL(str(binario))
    try:
        for s in (a,b):
            l='xline fl26_swiss_brregional '+' '.join(map(str,s))
            antes=[v for v in linhas if v.startswith(f'xline fl26_swiss_brregional {s[0]} ')]
            check(antes in ([],[l]),'Regulamento colidiu com outra fase')
            check(dll.fl26_swiss_brregional((ctypes.c_uint32*len(s))(*s),len(s))==s[7],'A DLL recusou a fase')
            if not antes:linhas.append(l)
    finally:
        FreeLibrary(dll._handle)
    sep='\r\n' if b'\r\n' in raw else '\n'
    texto=(sep.join(linhas)+sep).encode()
    validar_dll(binario,texto)
    arquivos={path:serializar(path,[regs[k] for k in sorted(regs)]),**dict.fromkeys(receitas,texto)}
    if modulo:
        r,a=(p/'fl26brasil.dll' for p in (mod,alvo/'FL26 Mod Studio/pack/modules'))
        check(r.read_bytes()==a.read_bytes(),'Cópias do módulo divergentes')
        arquivos.update(dict.fromkeys((r,a),binario.read_bytes()))
    gravar(arquivos,{p:p.read_bytes() for p in arquivos})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('--modulo',type=Path)
    a=p.parse_args()
    aplicar(a.candidata,a.modulo)
