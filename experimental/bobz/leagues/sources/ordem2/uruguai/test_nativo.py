"""Executa três edições da D sobre a mesma fonte usada para a DLL da candidata."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from divisional_d import AUF, DIR, configuracao, ordinal
from modulo_auf import aplicar_fontes

PROJECT=DIR.parents[2]
ZIG=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'


def preparar_fonte(fonte,src,extras=None):
    shutil.copytree(fonte,src,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    # O motor de partidas e a gravação do mundo ficam fora deste executável.
    # Os leitores de resultados, a classificação e o avanço de fases são os da DLL.
    stubs={'fl26swiss.c':{
        'static unsigned char* get_rec(uint16_t id)':'return reg_test(id);',
        'static unsigned char* orc_blk(void)':'return block_test;',
        'static unsigned char* ko_round(uint16_t reg, uint32_t kind)':'return round_test(reg,kind);',
        'static unsigned char* ko_match(uint16_t id)':'return match_test(id);',
        'static unsigned char* team_array(uint32_t* n)':'*n=0;return NULL;',
        'static int today(void)':'return day_test;',
        'static int abs_day(void)':'return year_test*365+day_test;',
        'static int rec_day(unsigned char* blk, uint16_t id)':'return id<76?dates[id]:-1;',
        'static void sched_rebuild(const char* why)':'return;',
        'static void state_store(void)':'return;',
        'static void state_sync(void)':'return;',
        'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'return;'},
        'brasil_engine.h':{
        'static unsigned char* br_matches(uint32_t* cap)':'return matches_test(cap);',
        'static void br_new_edition(uint16_t reg, const uint8_t* kinds, int nk, int year, const char* what)':'return;'},
        'brasil_regional.h':{
        'static void brreg_register(uint16_t reg, int year, const char* label)':'return;',
        'static int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
        '                          int year, int today_idx, int first, int second, int latest, const char* label)':
        'return schedule_test(reg,kind,field,ties,first,second);'}}
    for nome,funcoes in (extras or {}).items():
        stubs.setdefault(nome,{}).update(funcoes)
    for nome,funcoes in stubs.items():
        p=src/nome
        texto=p.read_text('utf8')
        for assinatura,corpo in funcoes.items():
            ancora=assinatura+'\n{'
            if texto.count(ancora)!=1:
                raise ValueError('Adaptador de bancada divergente: '+assinatura)
            texto=texto.replace(ancora,ancora+'\n  '+corpo)
        p.write_text(texto,'utf8')


def testar(fonte,destino):
    src=destino/'auf-fonte'
    preparar_fonte(fonte,src)
    exe=destino/'auf-replay.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_auf.c','-o',exe,'-lkernel32'],check=True)
    g,_,_,k=configuracao()
    nums=[*g,*k]
    for _,d,a,b,ga,gb,_ in AUF['jogos']:
        nums.extend((ordinal(d),a,b,ga,gb))
    for variante in range(3):
        subprocess.run([exe,str(variante)],input=' '.join(map(str,nums)),text=True,check=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-auf') as tmp:
        t=Path(tmp)
        fonte=Path(sys.argv[1]).resolve()
        if '--compor' in sys.argv:
            shutil.copytree(fonte,t/'brasil')
            fonte=t/'brasil'
            aplicar_fontes(fonte)
        testar(fonte,t)
