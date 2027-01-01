"""Confere as 620 partidas no escritor da DLL e as datas individuais da receita da candidata."""
import argparse
import ctypes
from pathlib import Path
import subprocess
import tempfile
from betplay import DADOS, DIR, EDICOES, PROJECT, campo, index, ordinal, regulamento, table_dir
from futve import DATAS, DESVIOS, GRADE, validar_dll


def verificar(alvo,fonte):
    m=alvo/'SiderAddons/modules';base=alvo/'SiderAddons/livecpk/_FL26Brasil'
    raw=(m/'fl26world.txt').read_bytes()
    assert raw==(base/'fl26world.txt').read_bytes()
    assert (m/'fl26brasil.dll').read_bytes()==(fonte/'fl26brasil.dll').read_bytes()
    linhas=raw.decode().splitlines()
    calendarios={}
    v=list(map(int,next(l for l in linhas if l.startswith(DATAS)).split()[2:]))
    i=0
    while i<len(v):
        r,n=v[i:i+2]
        if r in EDICOES:calendarios[r]=v[i+2:i+2+n]
        i+=2+n
    desvios=list(map(int,next(l for l in linhas if l.startswith(DESVIOS)).split()[2:]))
    assert desvios[0]==2026
    ajustes={(r,h,a,base):dest for r,h,a,base,dest in zip(*[iter(desvios[1:])]*5) if r in EDICOES}
    db=table_dir(base);ins=list(index(db/'CompetitionEntry.bin','CompetitionEntry').values())
    regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    dados=[]
    for r,etapas in EDICOES.items():
        comp=226 if r==340 else 122
        assert regs[r][8]==(comp&255) and regs[r][2320]==comp>>8
        _,ids=campo(ins,comp)
        grade,cal,_=regulamento(r,ids)
        assert calendarios[r]==cal[2:] and GRADE+' '.join(map(str,grade)) in linhas
        dados.extend((len(grade),*grade))
        for t,etapa in enumerate(etapas):
            for rodada,dia,h,a,x,y in DADOS[etapa]['jogos']:
                base_dia=calendarios[r][t*(len(ids)-1)+rodada-1]
                assert ajustes.pop((r,h,a,base_dia),base_dia)==ordinal(dia)
    assert not ajustes
    extras=[l for l in linhas if l.startswith(GRADE+'1193 ')]
    if extras:
        assert len(extras)==1 and 1193 in regs
        s=list(map(int,extras[0][len(GRADE):].split()))
        dados.extend((len(s),*s))
    controles=validar_dll(m/'fl26brasil.dll',raw)
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-andes') as tmp:
        exe=Path(tmp)/'replay.exe'
        subprocess.run([PROJECT/'.work/zig-0.15.2/ziglang/zig.exe','cc','-target','x86_64-windows-gnu','-O2',
                        '-UNDEBUG','-I',fonte,DIR/'test_betplay.c','-o',exe],check=True)
        subprocess.run([exe,str(3+len(extras))],text=True,input=' '.join(map(str,dados)),check=True)
    return controles


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path);p.add_argument('fonte',type=Path)
    a=p.parse_args();print(verificar(a.candidata.resolve(),a.fonte.resolve()))
