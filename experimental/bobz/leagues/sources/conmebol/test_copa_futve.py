"""Replay da Copa Venezuela com os registros e o motor esportivo da candidata."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
from copa_futve import COPA, DIR, GRUPO, FINAL, PROJECT, campo, formato, index, table_dir
from futve import DADOS, campeonato


def replay(alvo,fonte):
    mod=alvo/'SiderAddons/modules'
    mundo=alvo/'SiderAddons/livecpk/_FL26Brasil'
    receita=(mod/'fl26world.txt').read_bytes()
    assert receita==(mundo/'fl26world.txt').read_bytes() and (mod/'fl26brasil.dll').read_bytes()==(fonte/'fl26brasil.dll').read_bytes()
    linhas=receita.decode().splitlines()
    db=table_dir(mundo);rows=list(index(db/'CompetitionEntry.bin','CompetitionEntry').values())
    _,elite=campo(rows,236);_,baixa=campo(rows,339);_,inscritos=campo(rows,444)
    regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    assert len(inscritos)==19 and regs[GRUPO][9]==4 and regs[FINAL][9]==3 and 19456 not in regs
    assert all(' cup=546 ' not in l or (' cuplow=' not in l and ' cuptop=' not in l) for l in linhas)
    def diretiva(pref,spec):
        assert pref+' '+' '.join(map(str,spec)) in linhas
        return [len(spec),*spec]
    ins=diretiva('xline fl26_swiss_brgrid',campeonato(elite)[0])
    for ano in (2026,2027):
        grade,_,_,regra=formato(ano)
        ins+=diretiva('xline fl26_swiss_brgrid',grade)
        ins+=diretiva('xline fl26_swiss_brregional',regra)
    ins+=[len(baixa),*elite,*baixa]
    for n,d,a,b,x,y in DADOS['apertura']['jogos']:
        ins.extend((a,b,x,y))
    for n,d,a,b,x,y in COPA['jogos']:
        ins.extend((a,b,x,y))
    executar_replay(fonte,ins,'test_copa_futve.c')


def executar_replay(fonte,ins,programa,limite=190,join=None):
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-andes') as tmp:
        tmp=Path(tmp)
        src=tmp/'src'
        shutil.copytree(fonte,src,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
        subs={'fl26swiss.c': [('unsigned char* get_rec(uint16_t id)','test_rec(id)'),
                              ('unsigned char* ko_round(uint16_t reg, uint32_t kind)','test_round(reg,kind)'),
                              ('unsigned char* ko_match(uint16_t id)','test_match(id)'),
                              ('unsigned char* orc_blk(void)','cal'),
                              ('unsigned char* team_array(uint32_t* n)','test_teams(n)'),
                              ('int today(void)','day'),
                              ('int rec_day(unsigned char* blk, uint16_t id)',f'id>0 && id<={limite} ? test_day[id] : -1'),
                              ('void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)','test_list(reg,cl,n)'),
                              ('char start_stage(void* started, uint16_t id)','test_start(id)'),
                              ('void sched_rebuild(const char* why)','(void)0')],
              'brasil_engine.h':[('unsigned char* br_matches(uint32_t* cap)','test_matches(cap)')],
              'brasil_regional.h':[('int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
                                    '                          int year, int today_idx, int first, int second, int latest, const char* label)',
                                    'record_draw(reg,kind,field,ties,year,first,second)')]}
        if join:
            j=(join/'fl26join.c').read_text('utf8')
            a=j.index('static int cal_whole(');b=j.index('#ifndef FL26_JOIN_TEST',a)
            trecho=j[a:b]
            (src/'troca_ven.h').write_text('typedef int (*eligible_fn)(uint32_t);\n'+trecho,'utf8')
        for nome, itens in subs.items():
            p=src/nome;s=p.read_text('utf8')
            for assinatura,expr in itens:
                sig='static '+assinatura+'\n{'
                assert s.count(sig)==1,assinatura
                s=s.replace(sig,sig+'\n  return '+expr+';')
            if nome=='brasil_regional.h':
                first=s.index('static void brreg_tick(void)\n{')
                call='((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &list);'
                assert s[first:].count(call)==1
                s=s[:first]+s[first:].replace(call,'test_register(id);')
            p.write_text(s,'utf8')
        exe=tmp/'replay.exe'
        subprocess.run([PROJECT/'.work/zig-0.15.2/ziglang/zig.exe','cc','-target','x86_64-windows-gnu',
                        '-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,DIR/programa,'-o',exe,'-lkernel32'],check=True)
        subprocess.run([exe],input=' '.join(map(str,ins)),text=True,check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path);p.add_argument('fonte',type=Path)
    a=p.parse_args();replay(a.candidata.resolve(),a.fonte.resolve())
