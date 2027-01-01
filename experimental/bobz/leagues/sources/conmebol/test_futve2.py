"""Conferência da inscrição do Zamora B, das 256 vagas de jogos e dos 14 W.O. de 2026."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import subprocess
import tempfile
from futve import DATAS,DESVIOS,GRADE,PROJECT,validar_dll
from futve2 import DIR,DADOS,RID,ZAMORA,formato,ordinal
from integrar_piramides import campo,cid,index,table_dir,u32


def verificar(alvo,fonte):
    mundo=alvo/'SiderAddons/livecpk/_FL26Brasil'
    mod=alvo/'SiderAddons/modules'
    texto=(mundo/'fl26world.txt').read_bytes()
    assert texto==(mod/'fl26world.txt').read_bytes()
    assert (mod/'fl26brasil.dll').read_bytes()==(fonte/'fl26brasil.dll').read_bytes()
    linhas=texto.decode().splitlines()
    tab=table_dir(mundo)
    regs=index(tab/'CompetitionRegulation.bin','CompetitionRegulation')
    teams=index(tab/'Team.bin','Team')
    coaches=index(tab/'Coach.bin','Coach')
    players=index(tab/'Player.bin','Player')
    links=index(tab/'PlayerAssignment.bin','PlayerAssignment')
    ins=list(index(tab/'CompetitionEntry.bin','CompetitionEntry').values())
    _,ids=campo(ins,339)
    assert set(ids)==set(DADOS['ocidental']+DADOS['oriental']) and ids[-3:]==[73615,73625,ZAMORA]
    assert regs[346][11]&63==17 and cid(regs[346],8,2320)==339
    assert ZAMORA not in campo(ins,444)[1]
    assert [t for t in teams if (t&16383)==(ZAMORA&16383)]==[ZAMORA]
    assert teams[ZAMORA][368:438].split(b'\x00')[0].decode()=='Zamora FC B'
    assert coaches[u32(teams[ZAMORA],0)][8:54].split(b'\x00')[0].decode()=='Josué Ortiz'
    inscritos={u32(r,4) for r in links.values() if u32(r,8)==ZAMORA}
    assert len(inscritos)==23 and inscritos<=players.keys() and all(pid<=262143 for pid in inscritos)
    with (alvo/'Conferencia/ordem2/elenco-zamora.csv').open(encoding='utf-8-sig',newline='') as f:
        fichas=list(csv.DictReader(f,delimiter=';'))
    assert {int(r['player_id']) for r in fichas}==inscritos
    assert all(players[int(r['player_id'])][68:129].split(b'\x00')[0].decode()==r['nome'] for r in fichas)
    contagem=Counter(u32(r,4) for r in links.values() if u32(r,4) in inscritos and not (teams[u32(r,8)][83]&128))
    assert set(contagem.values())=={1}
    taticas={t for t,r in index(tab/'Tactics.bin','Tactics').items() if u32(r,4)==ZAMORA}
    assert len(taticas)==2 and all(sum(u32(r,0)==t for r in index(tab/'TacticsFormation.bin','TacticsFormation').values())==33 for t in taticas)
    grade,dias,ajustes=formato()
    assert GRADE+' '.join(map(str,grade)) in linhas and any(' clubs=17 legs=4 ' in l for l in linhas if l.startswith('league 346 '))
    v=list(map(int,next(l for l in linhas if l.startswith(DATAS)).split()[2:]));cal=None
    while v:
        r,n=v[:2]
        if r==RID:assert cal is None;cal=v[2:2+n]
        v=v[2+n:]
    assert cal==dias[2:]
    v=list(map(int,next(l for l in linhas if l.startswith(DESVIOS)).split()[2:]))
    assert v[0]==2026
    dev=[(r,h,a,b,d) for r,h,a,b,d in zip(*[iter(v[1:])]*5) if r==RID]
    assert [x for vals in dev for x in vals]==ajustes
    m={(r,h,a,b):d for r,h,a,b,d in dev}
    jornadas={(n,h,a) for n,h,a in zip(*[iter(grade[4:])]*3)}
    from futve2 import ORIENTE
    for n,d,h,a,_,_ in DADOS['jogos']:
        r=n if h in DADOS['ocidental'] else ORIENTE[n-1]
        assert (r,h,a) in jornadas and m.get((RID,h,a,cal[r-1]),cal[r-1])==ordinal(d)
    controles=validar_dll(mod/'fl26brasil.dll',texto)
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-andes') as tmp:
        exe=Path(tmp)/'replay.exe'
        subprocess.run([PROJECT/'.work/zig-0.15.2/ziglang/zig.exe','cc','-target','x86_64-windows-gnu','-UNDEBUG','-O2',
                        '-I',fonte,DIR/'test_futve2_grade.c','-o',exe],check=True)
        subprocess.run([exe],input=' '.join(map(str,grade)),text=True,check=True)
    return controles


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path);p.add_argument('fonte',type=Path)
    a=p.parse_args();print(verificar(a.candidata.resolve(),a.fonte.resolve()))
