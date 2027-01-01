"""Reproduz os 53 jogos da Copa de la Liga e a renovação das 16 vagas."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from copa_chile import COPA,DIR,PROJECT,diretivas,ordinal
from pacena import ZIG


def instrumentar(fonte,src):
    shutil.copytree(fonte,src,ignore=shutil.ignore_patterns('*.dll','*.exe','*.lib','*.pdb'))
    edit={'fl26swiss.c':[
        ('unsigned char* get_rec(uint16_t id)','reg(id)'),('unsigned char* orc_blk(void)','bloco'),
        ('unsigned char* ko_round(uint16_t reg, uint32_t kind)','rodada(reg,kind)'),
        ('unsigned char* ko_match(uint16_t id)','partida(id)'),('int today(void)','dia'),
        ('int rec_day(unsigned char* blk, uint16_t id)','datas[id]'),('unsigned char* team_array(uint32_t* n)','(*n=0,(unsigned char*)0)'),
        ('void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)','lista(reg,cl,n)'),
        ('char start_stage(void* started, uint16_t id)','iniciar(id)'),('void sched_rebuild(const char* why)','(void)0')],
        'brasil_engine.h':[('unsigned char* br_matches(uint32_t* cap)','partidas(cap)'),
        ('uint32_t br_registered_team(uint32_t id)','id<<14')],
        'brasil_regional.h':[('int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
        '                          int year, int today_idx, int first, int second, int latest, const char* label)',
        'agendar(reg,kind,field,ties,first,second)')]}
    for nome,objs in edit.items():
        p=src/nome;t=p.read_text('utf8')
        for h,expr in objs:
            chave='static '+h+'\n{'
            assert t.count(chave)==1,chave
            t=t.replace(chave,chave+'\n  return '+expr+';')
        if nome=='brasil_regional.h':
            pos=t.index('static void brreg_tick(void)\n{')
            ch='((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &list);'
            assert t[pos:].count(ch)==1
            t=t[:pos]+t[pos:].replace(ch,'registrar(id);')
        p.write_text(t,'utf8')
    return src


def testar(fonte,destino):
    src=instrumentar(fonte,destino/'chile-replay')
    exe=destino/'copa-chile.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_copa_chile.c','-o',exe,'-lkernel32'],check=True)
    grade,_,_,regra=diretivas()
    v=[len(grade),*grade,len(regra),*regra,*COPA['sementes_2025']]
    for r,d,*resto in COPA['jogos']:v.extend((r,ordinal(d),*resto))
    subprocess.run([exe],input=' '.join(map(str,v)),text=True,check=True)

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work') as pasta:testar(Path(sys.argv[1]),Path(pasta))
