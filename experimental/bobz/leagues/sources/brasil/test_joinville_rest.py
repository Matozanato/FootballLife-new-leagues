"""Executa o reconciliador com as coincidências da receita entre 711 e 965."""
import argparse
from collections import defaultdict
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

DIR=Path(__file__).resolve().parent
PROJECT=DIR.parents[1]


def testar(fonte,receita):
    dias={}
    jogos=defaultdict(list)
    linhas=receita.read_text('utf8').splitlines()
    regra,=[l.split()[2:] for l in linhas if l.startswith('xline fl26_swiss_br_dates ')]
    regra=list(map(int,regra))
    p=0
    while p<len(regra):
        rid,n=regra[p:p+2]
        dias[rid,n]=regra[p+2:p+2+n]
        p+=n+2
    for rid,clubes in ((711,10),(965,6)):
        grade,=[list(map(int,l.split()[2:])) for l in linhas if l.startswith(f'xline fl26_swiss_brgrid {rid} ')
                and int(l.split()[3])&255==clubes]
        for rodada,h,a in zip(grade[4::3],grade[5::3],grade[6::3],strict=True):
            if 73427 in (h,a):
                data=dias[rid,grade[2]][rodada-1]
                jogos[data].append((rid,data,h,a))
    conflitos=[j for d,j in sorted(jogos.items()) if len(j)>1]
    assert len(conflitos)==7 and all(sorted(t[0] for t in j)==[711,965] for j in conflitos)
    with TemporaryDirectory(dir=PROJECT/'.work') as tmp:
        local=Path(tmp)
        src=local/'brasil'
        shutil.copytree(fonte,src)
        arq=src/'fl26swiss.c'
        s=arq.read_text('utf8')
        for nome,original,novo in [
            ('static int br_club_booked(','((match_fn)(uintptr_t)(g_base + MATCH_RVA))(block, id)','partida(block,id)'),
            ('static void br_reconcile_rest(unsigned char* block)\n{',
             '(match_fn)(uintptr_t)(g_base + MATCH_RVA)','partida'),
            ('static void br_reconcile_rest(unsigned char* block)\n{',
             'sched_rebuild("Brazil football club recovery days")','rebuild_test()'),
            ('static int team_country(void* blk, uint32_t club)\n{',
             'static int team_country(void* blk, uint32_t club)\n{',
             'static int team_country(void* blk, uint32_t club)\n{ return 146;'),
        ]:
            inicio=s.index(nome)
            pos=s.index(original,inicio)
            s=s[:pos]+novo+s[pos+len(original):]
        arq.write_text(s,'utf8')
        zig=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
        exe=local/'joinville.exe'
        subprocess.run([zig,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                        '-I',src,DIR/'test_joinville_rest.c','-o',exe,'-lkernel32'],check=True)
        fixture=' '.join(str(v) for dupla in conflitos for jogo in dupla for v in jogo)
        subprocess.run([exe],input=fixture,text=True,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fonte',type=Path)
    parser.add_argument('receita',type=Path)
    args=parser.parse_args()
    testar(args.fonte,args.receita)
