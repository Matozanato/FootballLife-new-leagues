"""Instala e confere as janelas da 5ª fase da Copa do Brasil de 2027."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

DIR=Path(__file__).resolve().parent
ZIG=DIR.parents[1]/'.work/zig-0.15.2/ziglang/zig.exe'


def trocar(arquivo,antes,depois):
    txt=arquivo.read_text('utf8')
    if txt.count(antes)!=1:
        raise ValueError(f'Ponto de composição divergente em {arquivo.name}')
    arquivo.write_text(txt.replace(antes,depois),'utf8')


def aplicar(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.exe','*.pdb'))
    shutil.copy2(DIR/'copa_brasil_pre_lib_2027.h',fonte)
    arq=fonte/'brasil_copa.h'
    trocar(arq,'static void brcup_tick(void)\n{',
           '#include "copa_brasil_pre_lib_2027.h"\n\nstatic void brcup_tick(void)\n{')
    a='''        int made = brreg_schedule(brcup.reg, kind, field + j, size / 2, year, day, first, second,
                                  latest, "Copa do Brasil");
        if (!made && (unsigned)year == brcup.first_season &&'''
    b='''        uint16_t dias[16][2];
        int protegidos=0;
        if (r==4 && !window && brcup_pre_lib_edicao(year)) {
          for (unsigned t=0;t<size/2;t++) { dias[t][0]=first;dias[t][1]=second; }
          protegidos=brcup_pre_libertadores(field+j,size/2,year,dias);
        }
        int made = brreg_schedule_dates(brcup.reg,kind,field+j,size/2,year,day,first,second,latest,
                                        "Copa do Brasil",protegidos?dias:NULL);
        if (!made && !protegidos && (unsigned)year == brcup.first_season &&'''
    trocar(arq,a,b)
    arq=fonte/'brasil_regional.h'
    a=arq.read_text('utf8')
    ini=a.index('  const int inicio=first, volta=second;',a.index('static int brreg_schedule_dates('))
    fim=a.index('\n  return br_make_kind_dates(',ini)
    bloco=a[ini:fim]
    novo=bloco.replace('    if (reg != brcup.reg)',
        '''    int desde=today_idx;
    if (requested && reg==brcup.reg && brcup_pre_lib_edicao(year) && first==brcup.day[4][2] &&
        second==brcup.day[4][3] && desde<first) desde=first;
    if (reg != brcup.reg)''').replace('first, second, today_idx,','first, second, desde,').replace(
        'first, today_idx,','first, desde,')
    trocar(arq,bloco,novo)
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s',
                    '-o','fl26brasil.dll','fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def testar(fonte,receita=None):
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        pasta=Path(tmp);src=pasta/'fonte'
        shutil.copytree(fonte,src,ignore=shutil.ignore_patterns('*.dll','*.lib','*.exe'))
        a='static unsigned char* br_matches(uint32_t* cap)\n{'
        trocar(src/'brasil_engine.h',a,a+' return partidas(cap);')
        a='''static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,
                              const uint16_t dates[][2], const char* what)
{'''
        trocar(src/'brasil_engine.h',a,a+' return gravar(reg,kind,cl,n,d1,d2,dates);')
        controles=[]
        entrada=None
        if receita:
            a='static int brcup_saved_opening(uint32_t* ids)\n{'
            trocar(src/'brasil_copa.h',a,a+' return abertura_salva(ids);')
            controles.append('-DBRCUP_ABERTURA_TEST')
            [seed]=[l.split()[3:] for l in receita.read_text('utf8').splitlines()
                    if l.startswith('xline fl26_swiss_brcup_seed 2027 ')]
            assert len(set(seed))==len(seed)==128
            entrada=' '.join(seed)
        exe=pasta/'copa-br.exe'
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,*controles,
                        DIR/'test_copa_brasil_pre_lib_2027.c','-o',exe,'-lkernel32'],check=True)
        subprocess.run([exe],input=entrada,encoding='utf8',check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('fonte',type=Path)
    p.add_argument('--origem',type=Path)
    p.add_argument('--receita',type=Path)
    a=p.parse_args()
    fonte=a.fonte.resolve()
    if a.origem:aplicar(a.origem.resolve(strict=True),fonte)
    testar(fonte,a.receita)
