"""Exercita o calendário colombiano pelas funções que registram fases e publicam os dois campeões."""
import argparse
from pathlib import Path
from betplay import DADOS, regulamento
from betplay_finais import GRUPO, HIST, NOME, configuracao
from integrar_piramides import campo, cid, index, table_dir
from test_copa_futve import executar_replay


def verificar(alvo,fonte):
    mod=alvo/'SiderAddons/modules'
    mundo=alvo/'SiderAddons/livecpk/_FL26Brasil'
    receita=(mod/'fl26world.txt').read_bytes()
    assert receita==(mundo/'fl26world.txt').read_bytes()
    assert (mod/'fl26brasil.dll').read_bytes()==(fonte/'fl26brasil.dll').read_bytes()
    db=table_dir(mundo)
    regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    for rid in (168,169,160,161,GRUPO):
        assert cid(regs[rid],8,2320)==122
    row=regs[GRUPO]
    assert row[1170:1202]==regs[169][1170:1202] and row[9]==4 and row[11]&63==8
    for block in (20,1202):
        for j in range(10):
            assert row[block+115*j:block+115*(j+1)].split(b'\0',1)[0]==NOME.encode()
    _,ids=campo(list(index(db/'CompetitionEntry.bin','CompetitionEntry').values()),122)
    grade,_,_,a,b=configuracao(ids)
    linhas=receita.decode().splitlines()
    ins=[]
    for cmd,s in [('brgrid',regulamento(168,ids)[0]),('brgrid',regulamento(169,ids)[0]),
                  ('brgrid',grade),('brregional',a),('brregional',b)]:
        assert 'xline fl26_swiss_'+cmd+' '+' '.join(map(str,s)) in linhas
        ins.extend((len(s),*s))
    for phase in ('168 160','169 1193','1193 161'):
        assert 'lphase '+phase+' 2' in linhas
    for pref in ('xline fl26_swiss_rshape ','jline fl26_join_rshape '):
        linha,=[v for v in linhas if v.startswith(pref)]
        formas=list(map(int,linha[len(pref):].split()))
        assert [GRUPO,2026,8,2] in [formas[i:i+4] for i in range(0,len(formas),4)]
    ins.extend(ids)
    for fase in ('A1','A2'):
        for rnd,d,h,v,x,y in DADOS[fase]['jogos']:ins.extend((h,v,x,y))
        ins.extend(row[0] for row in DADOS[fase]['tabela'][:8])
    for fase,d,h,v,x,y,ph,pv in HIST['apertura']:ins.extend((h,v,x,y,ph,pv))
    for rnd,d,h,v,x,y in HIST['cuadrangulares']:
        ins.extend((h,v,255 if x is None else x,255 if y is None else y))
    executar_replay(fonte,ins,'test_betplay_finais.c',500)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('fonte',type=Path)
    args=p.parse_args()
    verificar(args.candidata.resolve(),args.fonte.resolve())
