"""Reproduz os resultados, as eliminatórias e a troca anual com as fontes das duas DLLs da candidata."""
import argparse
from pathlib import Path
from ascenso_futve2 import FINAL,regra
from futve2 import DADOS,formato
from futve import DADOS as PRIMEIRA,campeonato
from integrar_piramides import campo,cid,index,table_dir
from test_copa_futve import executar_replay


def replay(alvo,fonte,join):
    mod=alvo/'SiderAddons/modules';mundo=alvo/'SiderAddons/livecpk/_FL26Brasil'
    receita=(mod/'fl26world.txt').read_bytes()
    assert receita==(mundo/'fl26world.txt').read_bytes()
    assert (mod/'fl26brasil.dll').read_bytes()==(fonte/'fl26brasil.dll').read_bytes()
    assert (mod/'fl26join.dll').read_bytes()==(join/'fl26join.dll').read_bytes()
    db=table_dir(mundo);regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    assert cid(regs[FINAL],8,2320)==339 and regs[FINAL][9]==3 and (regs[FINAL][11]&63)==8
    assert regs[FINAL][1170:1202]==regs[720][1170:1202]
    for start in (20,1202):
        for lang in range(10): assert regs[FINAL][start+115*lang:start+115*(lang+1)].split(b'\0',1)[0]==b'Liga FUTVE 2 - Fase Final'
    inscritos=list(index(db/'CompetitionEntry.bin','CompetitionEntry').values())
    _,a=campo(inscritos,236);_,b=campo(inscritos,339)
    lines=receita.decode().splitlines();ins=[]
    assert 'lphase 346 1370 2' in lines
    for nome,s in [('brgrid',campeonato(a)[0]),('brgrid',formato()[0]),('brregional',regra(2026)),('brregional',regra(2027))]:
        assert 'xline fl26_swiss_'+nome+' '+' '.join(map(str,s)) in lines
        ins.extend((len(s),*s))
    ins.extend(a+b)
    for r,d,h,v,x,y in PRIMEIRA['apertura']['jogos']+PRIMEIRA['clausura']['jogos']+DADOS['jogos']+DADOS['administrativos']:
        ins.extend((h,v,x,y))
    for id in DADOS['ocidental']+DADOS['oriental']:ins.extend((id,*DADOS['classificacao'][str(id)]))
    executar_replay(fonte,ins,'test_ascenso_futve2.c',470,join)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path);p.add_argument('fonte',type=Path);p.add_argument('join',type=Path)
    a=p.parse_args();replay(a.candidata.resolve(),a.fonte.resolve(),a.join.resolve())
